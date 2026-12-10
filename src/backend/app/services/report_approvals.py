"""Human approval is the only transition that may prepare report deliveries."""

from datetime import UTC, datetime, time
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import User, WebhookEndpoint
from app.models.report_approvals import ReportDelivery, ReportDraft
from app.reports import queries, scheduled, service
from app.schemas.report_approvals import (
    ApproveReport,
    CreateReport,
    DeliveryDetail,
    EditReport,
    EmailRecipient,
    ReportDetail,
    ReportKind,
    ReportList,
    ReportOptions,
    ReportSnapshot,
)
from app.services.audit import record_audit
from app.services.integration_events import PATHS


def require_manager(actor: User) -> None:
    if not actor.is_active or actor.role not in scheduled.MANAGERS:
        raise AppError("FORBIDDEN", "Chỉ quản lý được xem và duyệt báo cáo nhóm.", 403)


def _row(session: Session, actor: User, report_id: UUID, *, lock: bool = False) -> ReportDraft:
    require_manager(actor)
    query = select(ReportDraft).where(ReportDraft.id == report_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    row = session.scalar(query)
    if row is None:
        raise AppError("NOT_FOUND", "Không tìm thấy bản nháp báo cáo.", 404)
    return row


def _detail(session: Session, row: ReportDraft) -> ReportDetail:
    deliveries = session.execute(
        select(ReportDelivery, User.full_name)
        .outerjoin(User, User.id == ReportDelivery.recipient_id)
        .where(ReportDelivery.report_id == row.id)
        .order_by(ReportDelivery.channel, ReportDelivery.recipient_id, ReportDelivery.id)
    )
    return ReportDetail(
        **{name: getattr(row, name) for name in ReportDetail.model_fields if name != "deliveries"},
        deliveries=[
            DeliveryDetail(
                id=item.id,
                channel=item.channel,
                recipient_id=item.recipient_id,
                recipient_name=name,
                status=item.status,
                sent_at=item.sent_at,
                error_code=item.last_error_code,
            )
            for item, name in deliveries
        ],
    )


def detail(session: Session, actor: User, report_id: UUID) -> ReportDetail:
    return _detail(session, _row(session, actor, report_id))


def list_drafts(session: Session, actor: User, *, page: int, page_size: int) -> ReportList:
    require_manager(actor)
    total = session.scalar(select(func.count()).select_from(ReportDraft)) or 0
    rows = session.scalars(
        select(ReportDraft)
        .order_by(ReportDraft.created_at.desc(), ReportDraft.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return ReportList(items=[_detail(session, row) for row in rows], total=total)


def options(session: Session, actor: User) -> ReportOptions:
    require_manager(actor)
    return ReportOptions(
        email_recipients=[
            EmailRecipient(id=user.id, full_name=user.full_name, email=user.email)
            for user in scheduled.recipients(session)
        ],
        telegram_enabled=get_settings().integration_webhooks_enabled
        and session.scalar(
            select(WebhookEndpoint.id).where(
                WebhookEndpoint.path == PATHS["daily-report"], WebhookEndpoint.enabled.is_(True)
            )
        )
        is not None,
    )


def _create(
    session: Session, actor: User, kind: ReportKind, now: datetime, *, created_by: UUID | None
) -> tuple[ReportDraft, bool]:
    require_manager(actor)
    try:
        params = scheduled.report_input(kind, now)
    except (ValueError, OverflowError):
        raise AppError("VALIDATION_ERROR", "Kỳ báo cáo không hợp lệ.", 422) from None
    # A period is shared across managers and producer retries; the lock also
    # protects the absent row without recovering from an aborted transaction.
    session.execute(select(func.pg_advisory_xact_lock(450045)))
    existing = session.scalar(
        select(ReportDraft).where(
            ReportDraft.kind == kind,
            ReportDraft.from_date == params.from_date,
            ReportDraft.to_date == params.to_date,
        )
    )
    if existing is not None:
        return existing, False
    metrics = service.summary(session, actor, params, now=now).metrics
    snapshot = ReportSnapshot(
        new_cvs=metrics.new_cvs,
        screened=metrics.screened,
        submitted=metrics.submitted,
        interviews=metrics.interviews.total,
        offers=metrics.offers,
        placements=metrics.placements,
        overdue_jobs=metrics.overdue_jobs,
    )
    row = ReportDraft(
        kind=kind,
        from_date=params.from_date,
        to_date=params.to_date,
        as_of=now,
        snapshot=snapshot.model_dump(),
        created_by=created_by,
    )
    session.add(row)
    session.flush()
    record_audit(
        session,
        actor_id=created_by,
        action="report.draft_created",
        entity="report_draft",
        entity_id=row.id,
        details={"revision": row.revision, "kind": kind},
    )
    return row, True


def schedule_draft(
    session: Session, kind: ReportKind, now: datetime
) -> tuple[ReportDraft | None, bool]:
    actors = scheduled.recipients(session)
    if not actors:
        return None, False
    row, created = _create(session, actors[0], kind, now, created_by=None)
    session.commit()
    return row, created


def dispatch_generation(report_id: UUID) -> None:
    from app.workers.reports import generate_report_draft

    try:
        generate_report_draft.apply_async(args=[str(report_id)])
    except Exception:
        # The committed pending draft remains recoverable by a repeated create.
        pass


def create(session: Session, actor: User, body: CreateReport) -> ReportDetail:
    require_manager(actor)
    now = datetime.now(UTC)
    if body.report_date is not None:
        now = datetime.combine(body.report_date, time(18), queries.VIETNAM).astimezone(UTC)
    row, _ = _create(session, actor, body.kind, now, created_by=actor.id)
    session.commit()
    if row.status == "pending":
        dispatch_generation(row.id)
    return _detail(session, row)


def _check_revision(row: ReportDraft, revision: int) -> None:
    if row.revision != revision:
        raise AppError("REPORT_STALE", "Báo cáo đã thay đổi. Vui lòng tải lại.", 409)


def _editable(row: ReportDraft) -> None:
    if row.status == "approved":
        raise AppError("REPORT_APPROVED", "Báo cáo đã duyệt và không thể chỉnh sửa.", 409)


def edit(session: Session, actor: User, report_id: UUID, body: EditReport) -> ReportDetail:
    from hr_ats_ai.report_narrative import validate_report_text

    row = _row(session, actor, report_id, lock=True)
    _check_revision(row, body.expected_revision)
    _editable(row)
    if row.status != "ready":
        raise AppError("REPORT_NOT_READY", "Báo cáo chưa sẵn sàng để chỉnh sửa.", 409)
    try:
        row.text = validate_report_text(body.text, human=True)
    except ValueError:
        raise AppError("REPORT_TEXT_INVALID", "Nội dung báo cáo không hợp lệ.", 422) from None
    row.revision += 1
    record_audit(
        session,
        actor_id=actor.id,
        action="report.draft_edited",
        entity="report_draft",
        entity_id=row.id,
        details={"revision": row.revision},
    )
    session.commit()
    return _detail(session, row)


def regenerate(session: Session, actor: User, report_id: UUID, revision: int) -> ReportDetail:
    row = _row(session, actor, report_id, lock=True)
    _check_revision(row, revision)
    _editable(row)
    row.revision += 1
    row.status = "pending"
    row.text = row.ai_text = row.ai_model = row.ai_prompt_version = None
    record_audit(
        session,
        actor_id=actor.id,
        action="report.draft_regenerated",
        entity="report_draft",
        entity_id=row.id,
        details={"revision": row.revision},
    )
    session.commit()
    dispatch_generation(row.id)
    return _detail(session, row)


def approve(session: Session, actor: User, report_id: UUID, body: ApproveReport) -> ReportDetail:
    from app.services.report_delivery import dispatch_deliveries, prepare_deliveries

    row = _row(session, actor, report_id, lock=True)
    _check_revision(row, body.expected_revision)
    if row.status == "approved":
        deliveries = list(
            session.scalars(select(ReportDelivery).where(ReportDelivery.report_id == row.id))
        )
        emails = {item.recipient_id for item in deliveries if item.channel == "email"}
        telegram = any(item.channel == "telegram" for item in deliveries)
        if emails != set(body.email_recipient_ids) or telegram != body.send_telegram:
            raise AppError("REPORT_APPROVED", "Báo cáo đã được duyệt với đích gửi khác.", 409)
        session.commit()
        # Repeating the same approval also recovers a crash after its commit
        # but before publish. Delivery checkpoints still suppress actual repeats.
        dispatch_deliveries(session, row.id)
        return _detail(session, row)
    if row.status != "ready" or not row.text:
        raise AppError("REPORT_NOT_READY", "Báo cáo chưa sẵn sàng để duyệt.", 409)
    selected = set(
        session.scalars(
            select(User.id).where(
                User.id.in_(body.email_recipient_ids),
                User.is_active.is_(True),
                User.role.in_(scheduled.MANAGERS),
            )
        )
    )
    if selected != set(body.email_recipient_ids):
        raise AppError(
            "REPORT_RECIPIENT_INVALID", "Người nhận không còn quyền xem báo cáo nhóm.", 409
        )
    with session.begin_nested():
        row.status = "approved"
        row.approved_by = actor.id
        row.approved_at = datetime.now(UTC)
        row.approved_revision = row.revision
        prepare_deliveries(session, row, actor, body.email_recipient_ids, body.send_telegram)
        record_audit(
            session,
            actor_id=actor.id,
            action="report.approved",
            entity="report_draft",
            entity_id=row.id,
            details={
                "revision": row.revision,
                "email_targets": len(selected),
                "telegram": body.send_telegram,
            },
        )
    session.commit()
    dispatch_deliveries(session, row.id)
    return _detail(session, row)


def retry(session: Session, actor: User, report_id: UUID, delivery_id: UUID) -> ReportDetail:
    from app.services.report_delivery import dispatch_deliveries, retry_delivery

    row = _row(session, actor, report_id, lock=True)
    retry_delivery(session, actor, row, delivery_id)
    session.commit()
    dispatch_deliveries(session, row.id)
    return _detail(session, row)


def generate_draft(report_id: UUID) -> bool:
    """Release the DB transaction before the provider and apply only the claimed revision."""
    from hr_ats_ai.llm import LLMUsageRecord, capture_llm_usage
    from hr_ats_ai.report_narrative import generate_report_narrative

    from app.services.operations import record_llm_usage
    from app.workers.tasks import worker_session

    with worker_session() as session:
        claimed = session.execute(
            update(ReportDraft)
            .where(ReportDraft.id == report_id, ReportDraft.status == "pending")
            .values(status="generating")
            .returning(ReportDraft.revision, ReportDraft.snapshot)
        ).first()
        session.commit()
    if claimed is None:
        return False
    revision, snapshot = claimed
    usage_records: list[LLMUsageRecord] = []
    try:
        safe_snapshot = ReportSnapshot.model_validate(snapshot).model_dump()
        with capture_llm_usage() as captured:
            try:
                result = generate_report_narrative(safe_snapshot)
            finally:
                usage_records.extend(captured)
        values = {
            "status": "ready",
            "text": result.text,
            "ai_text": result.text,
            "ai_model": result.model,
            "ai_prompt_version": result.prompt_version,
        }
    except Exception:
        # Exception messages and model output may contain private provider data.
        values = {"status": "failed"}
    with worker_session() as session:
        changed = session.execute(
            update(ReportDraft)
            .where(
                ReportDraft.id == report_id,
                ReportDraft.status == "generating",
                ReportDraft.revision == revision,
            )
            .values(**values)
            .returning(ReportDraft.id)
        ).scalar_one_or_none()
        if usage_records:
            record_llm_usage(session, usage_records, task="report_narrative")
        if changed:
            record_audit(
                session,
                actor_id=None,
                action="report.generation_completed"
                if values["status"] == "ready"
                else "report.generation_failed",
                entity="report_draft",
                entity_id=report_id,
                details={"revision": revision},
            )
        session.commit()
    return changed is not None
