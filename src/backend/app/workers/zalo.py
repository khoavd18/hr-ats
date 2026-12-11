"""Celery worker for human-confirmed Zalo ZNS template messages (IDs only in task args)."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from sqlalchemy import func, select

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.permissions import authorize
from app.models import User, ZaloMessage, ZaloTemplate
from app.services.applications import eligible_candidate
from app.services.audit import record_audit
from app.services.profile import accessible_application
from app.services.zalo import validate_template_data
from app.workers.celery_app import celery_app
from app.workers.tasks import worker_session
from app.zalo import client as zalo_client

ZALO_RATE_LOCK_ID = 230051


@celery_app.task(name="send_zalo_message", acks_late=True)
def send_zalo_message(message_id: str, tracking_id: str, scheduled_for: str) -> None:
    try:
        record_id = UUID(message_id)
    except (ValueError, TypeError, AttributeError):
        return
    with worker_session() as session:
        session.execute(select(func.pg_advisory_xact_lock(ZALO_RATE_LOCK_ID)))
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
            or row.scheduled_for.isoformat() != scheduled_for
        ):
            return
        now = datetime.now(UTC)
        settings = get_settings()
        if not settings.zalo_zns_enabled:
            row.status = "failed"
            row.error_code = "INTEGRATION_DISABLED"
            row.updated_at = now
            session.commit()
            return
        if row.confirmed_by is None or row.application_id is None or row.template_id is None:
            row.status = "failed"
            row.error_code = "ZALO_NOT_CONFIRMED"
            row.updated_at = now
            session.commit()
            return
        confirmer = session.get(User, row.confirmed_by, populate_existing=True)
        template = session.get(ZaloTemplate, row.template_id, populate_existing=True)
        phone = zalo_client.normalize_vn_phone(row.to_phone)
        try:
            if confirmer is None or not confirmer.is_active:
                raise AppError("FORBIDDEN", "Tài khoản xác nhận không còn hoạt động.", 403)
            application = accessible_application(session, confirmer, row.application_id)
            authorize(confirmer, "emails.send", application, session=session)
            candidate = eligible_candidate(session, application.candidate_id)
            if candidate.consent_at is None:
                raise AppError("CONSENT_REQUIRED", "Thiếu bằng chứng đồng ý.", 422)
            if template is None or not template.is_active:
                raise AppError("ZALO_TEMPLATE_INACTIVE", "Mẫu ngừng sử dụng.", 409)
            if phone is None:
                raise AppError("INVALID_PHONE", "Số điện thoại không hợp lệ.", 422)
            cleaned_data = validate_template_data(
                row.template_data, list(template.param_keys or [])
            )
        except AppError as exc:
            row.status = "failed"
            row.error_code = exc.code[:64]
            row.updated_at = now
            session.commit()
            return

        window_start = now - timedelta(hours=1)
        sent_last_hour = (
            session.scalar(
                select(func.count())
                .select_from(ZaloMessage)
                .where(ZaloMessage.status == "sent", ZaloMessage.sent_at >= window_start)
            )
            or 0
        )
        if sent_last_hour >= settings.zalo_zns_rate_limit_per_hour:
            row.status = "failed"
            row.error_code = "ZALO_RATE_LIMITED"
            row.updated_at = now
            session.commit()
            return

        try:
            external_id = zalo_client.send_template(
                settings,
                phone=phone,
                template_id=template.template_id,
                template_data=cleaned_data,
                tracking_id=tracking_id,
            )
        except zalo_client.ZaloClientError as exc:
            row.status = "failed"
            row.error_code = exc.code[:64]
            row.updated_at = now
            session.commit()
            return

        row.status = "sent"
        row.external_message_id = external_id
        row.sent_at = now
        row.error_code = None
        row.updated_at = now
        record_audit(
            session,
            actor_id=confirmer.id,
            action="zalo.message_sent",
            entity="zalo_message",
            entity_id=row.id,
            details={
                "application_id": str(row.application_id),
                "template_id": str(row.template_id),
            },
        )
        session.commit()
