"""Celery worker for human-confirmed Zalo ZNS template messages (2-phase claim, IDs only)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import and_, func, or_, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.permissions import authorize
from app.models import User, ZaloMessage, ZaloTemplate
from app.services.applications import application_for_update, eligible_candidate
from app.services.audit import record_audit
from app.services.zalo import validate_template_data
from app.workers.celery_app import celery_app
from app.workers.tasks import worker_session
from app.zalo import client as zalo_client

ZALO_RATE_LOCK_ID = 230051
SENDING_LEASE_MINUTES = 5


def _parse_utc(raw: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        return None
    return parsed.astimezone(UTC)


def _fail_row(row: ZaloMessage, code: str, now: datetime) -> None:
    row.status = "failed"
    row.error_code = code[:64]
    row.scheduled_for = None
    row.updated_at = now


@celery_app.task(name="send_zalo_message", acks_late=True)
def send_zalo_message(message_id: str, tracking_id: str, scheduled_for: str) -> None:
    try:
        record_id = UUID(message_id)
    except (ValueError, TypeError, AttributeError):
        return
    expected_time = _parse_utc(scheduled_for)
    if expected_time is None:
        return

    claim: tuple[UUID, UUID, UUID, str, str, dict[str, str]] | None = None
    settings = get_settings()

    # Phase 1: short claim transaction (Application -> Candidate -> ZaloMessage) under rate lock.
    with worker_session() as session:
        session.execute(select(func.pg_advisory_xact_lock(ZALO_RATE_LOCK_ID)))
        application_id = session.scalar(
            select(ZaloMessage.application_id).where(
                ZaloMessage.id == record_id, ZaloMessage.deleted_at.is_(None)
            )
        )
        if application_id is None:
            return
        application = application_for_update(session, application_id)
        candidate_ok = True
        candidate = None
        if application is not None and application.deleted_at is None:
            try:
                candidate = eligible_candidate(session, application.candidate_id, lock=True)
            except AppError:
                candidate_ok = False
        row = session.scalar(
            select(ZaloMessage)
            .where(ZaloMessage.id == record_id, ZaloMessage.deleted_at.is_(None))
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if (
            row is None
            or row.status != "queued"
            or row.tracking_id != tracking_id
            or row.scheduled_for is None
            or row.scheduled_for.astimezone(UTC) != expected_time
        ):
            return
        now = datetime.now(UTC)
        if not settings.zalo_zns_enabled:
            _fail_row(row, "INTEGRATION_DISABLED", now)
            session.commit()
            return
        if row.confirmed_by is None or row.template_id is None:
            _fail_row(row, "ZALO_NOT_CONFIRMED", now)
            session.commit()
            return
        confirmer = session.get(User, row.confirmed_by, populate_existing=True)
        template = session.get(ZaloTemplate, row.template_id, populate_existing=True)
        phone = zalo_client.normalize_vn_phone(row.to_phone)
        try:
            if confirmer is None or not confirmer.is_active:
                raise AppError("FORBIDDEN", "Tài khoản xác nhận không còn hoạt động.", 403)
            if application is None or application.deleted_at is not None or not candidate_ok:
                raise AppError("NOT_FOUND", "Không tìm thấy hồ sơ ứng viên.", 404)
            assert candidate is not None
            authorize(confirmer, "emails.send", application, session=session)
            if candidate.consent_at is None:
                raise AppError("CONSENT_REQUIRED", "Thiếu bằng chứng đồng ý.", 422)
            stored_phone = zalo_client.normalize_vn_phone(candidate.phone)
            if phone is None or stored_phone is None:
                raise AppError("INVALID_PHONE", "Số điện thoại không hợp lệ.", 422)
            if phone != stored_phone:
                raise AppError("PHONE_MISMATCH", "Số điện thoại không khớp hồ sơ ứng viên.", 422)
            if template is None or not template.is_active:
                raise AppError("ZALO_TEMPLATE_INACTIVE", "Mẫu ngừng sử dụng.", 409)
            cleaned_data = validate_template_data(
                row.template_data, list(template.param_keys or [])
            )
        except AppError as exc:
            _fail_row(row, exc.code, now)
            session.commit()
            return

        window_start = now - timedelta(hours=1)
        lease_cutoff = now - timedelta(minutes=SENDING_LEASE_MINUTES)
        used_last_hour = (
            session.scalar(
                select(func.count())
                .select_from(ZaloMessage)
                .where(
                    or_(
                        and_(ZaloMessage.status == "sent", ZaloMessage.sent_at >= window_start),
                        and_(
                            ZaloMessage.status == "sending",
                            ZaloMessage.updated_at >= lease_cutoff,
                        ),
                    )
                )
            )
            or 0
        )
        if used_last_hour >= settings.zalo_zns_rate_limit_per_hour:
            _fail_row(row, "ZALO_RATE_LIMITED", now)
            session.commit()
            return

        row.status = "sending"
        row.updated_at = now
        claim = (
            confirmer.id,
            application.id,
            template.id,
            phone,
            template.template_id,
            cleaned_data,
        )
        session.commit()

    # Phase 2: outbound HTTPS call strictly outside any DB transaction or advisory lock.
    assert claim is not None
    confirmer_id, claimed_app_id, claimed_template_uuid, phone, template_code, cleaned_data = claim
    external_id: str | None = None
    failure_code: str | None = None
    try:
        external_id = zalo_client.send_template(
            settings,
            phone=phone,
            template_id=template_code,
            template_data=cleaned_data,
            tracking_id=tracking_id,
            secret_store=zalo_client.DbSecretStore(worker_session),
        )
    except zalo_client.ZaloClientError as exc:
        failure_code = exc.code[:64]
    except Exception:
        failure_code = "ZALO_UNEXPECTED_ERROR"

    # Phase 3: short finalize transaction that never overwrites a concurrent purge.
    with worker_session() as session:
        row = session.scalar(
            select(ZaloMessage)
            .where(
                ZaloMessage.id == record_id,
                ZaloMessage.status == "sending",
                ZaloMessage.tracking_id == tracking_id,
                ZaloMessage.deleted_at.is_(None),
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if row is None:
            return
        finished_at = datetime.now(UTC)
        if failure_code is not None:
            _fail_row(row, failure_code, finished_at)
        else:
            row.status = "sent"
            row.external_message_id = external_id
            row.sent_at = finished_at
            row.scheduled_for = None
            row.error_code = None
            row.updated_at = finished_at
            record_audit(
                session,
                actor_id=confirmer_id,
                action="zalo.message_sent",
                entity="zalo_message",
                entity_id=row.id,
                details={
                    "application_id": str(claimed_app_id),
                    "template_id": str(claimed_template_uuid),
                },
            )
        session.commit()


def recover_stuck_messages(session: Session, now: datetime) -> int:
    """Fail ZaloMessage rows stuck in 'sending' past the lease so HR can inspect and retry."""
    cutoff = now - timedelta(minutes=SENDING_LEASE_MINUTES)
    stuck_ids = (
        select(ZaloMessage.id)
        .where(
            ZaloMessage.status == "sending",
            ZaloMessage.deleted_at.is_(None),
            ZaloMessage.updated_at <= cutoff,
        )
        .order_by(ZaloMessage.id)
        .with_for_update(skip_locked=True)
    )
    recovered_ids = session.scalars(
        update(ZaloMessage)
        .where(ZaloMessage.id.in_(stuck_ids))
        .values(
            status="failed",
            error_code="ZALO_WORKER_TIMEOUT",
            scheduled_for=None,
            updated_at=now,
        )
        .returning(ZaloMessage.id)
    ).all()
    session.commit()
    return len(recovered_ids)


@celery_app.task(name="recover_stuck_zalo_messages")
def recover_stuck_zalo_messages() -> None:
    with worker_session() as session:
        recover_stuck_messages(session, datetime.now(UTC))
