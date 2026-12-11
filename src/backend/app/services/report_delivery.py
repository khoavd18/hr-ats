"""Only frozen, human-approved aggregate reports can cross a delivery boundary."""

from datetime import UTC, datetime, timedelta
from html import escape
from typing import Annotated, Literal
from uuid import NAMESPACE_URL, UUID, uuid4, uuid5

from hr_ats_ai.report_narrative import validate_report_text
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import EmailMessage, IntegrationEvent, User, WebhookEndpoint
from app.models.enums import EmailStatus
from app.models.report_approvals import ReportDelivery, ReportDraft
from app.models.users import UserRole
from app.schemas.report_approvals import ReportSnapshot
from app.schemas.users import InputModel
from app.services.audit import record_audit
from app.services.integration_events import PATHS, queue_notification

MANAGERS = (UserRole.admin, UserRole.lead)
LABELS = {
    "new_cvs": "CV mới",
    "screened": "Đã sàng lọc",
    "submitted": "Đã gửi đơn vị tuyển",
    "interviews": "Lịch phỏng vấn",
    "offers": "Offer",
    "placements": "Nhận việc",
    "overdue_jobs": "Job trễ hạn hiện tại",
}
Revision = Annotated[int, Field(strict=True, ge=1, le=2147483647)]


class ReportClaim(InputModel):
    delivery_id: UUID  # Signed outbox delivery, never a caller-chosen recipient.
    revision: Revision


class ReportReceipt(ReportClaim):
    outcome: Literal["sent", "failed", "uncertain"]
    telegram_message_id: Annotated[int, Field(strict=True, ge=1)] | None = None


class ClaimedReport(InputModel):
    send: bool
    delivered: bool
    revision: int
    message: str | None = None


def _manager(session: Session, user_id: UUID | None) -> User:
    actor = session.get(User, user_id, populate_existing=True) if user_id else None
    if actor is None or not actor.is_active or actor.role not in MANAGERS:
        raise AppError("REPORT_FORBIDDEN", "Không còn quyền gửi báo cáo này.", 403)
    return actor


def _approved(session: Session, row: ReportDraft) -> None:
    if row.status != "approved" or row.approved_revision != row.revision or not row.approved_at:
        raise AppError("REPORT_NOT_APPROVED", "Báo cáo chưa được quản lý duyệt.", 409)
    _manager(session, row.approved_by)


def report_message(row: ReportDraft) -> str:
    try:
        snapshot = ReportSnapshot.model_validate(row.snapshot).model_dump()
        comment = validate_report_text(row.text or "", human=True)
    except ValueError:
        raise AppError("REPORT_INVALID", "Nội dung báo cáo không hợp lệ.", 409) from None
    label = "ngày" if row.kind == "daily" else "tuần"
    period = f"{row.from_date:%d/%m/%Y} – {row.to_date - timedelta(days=1):%d/%m/%Y}"
    message = "\n".join(
        [
            f"Báo cáo tuyển dụng {label}: {period}",
            "Định nghĩa KPI: Bản nháp — chưa được duyệt.",
            *[f"{LABELS[key]}: {value}" for key, value in snapshot.items()],
            "",
            "Nhận xét đã duyệt:",
            comment,
        ]
    )
    # Conservative UTF-16 bound also accommodates non-BMP characters in comments.
    if len(message.encode("utf-16-le")) // 2 > 4096:
        raise AppError("REPORT_TOO_LONG", "Báo cáo vượt giới hạn gửi Telegram.", 422)
    return message


def _email_content(row: ReportDraft) -> tuple[str, str]:
    message = report_message(row)
    return message.splitlines()[0], (
        '<!doctype html><html lang="vi"><body><pre style="white-space:pre-wrap">'
        + escape(message)
        + "</pre></body></html>"
    )


def _queue_telegram(session: Session, report: ReportDraft, delivery: ReportDelivery) -> None:
    settings = get_settings()
    enabled = session.scalar(
        select(WebhookEndpoint.enabled).where(WebhookEndpoint.path == PATHS["daily-report"])
    )
    if not settings.integration_webhooks_enabled or enabled is not True:
        raise AppError("INTEGRATION_DISABLED", "Chưa bật gửi báo cáo qua Telegram.", 409)
    event_id = queue_notification(
        session,
        "report.approved",
        uuid4(),
        {"report_id": str(report.id), "revision": report.revision},
        datetime.now(UTC),
    )
    if event_id is None:
        raise AppError("INTEGRATION_DISABLED", "Chưa bật gửi báo cáo qua Telegram.", 409)
    delivery.integration_event_id = event_id


def prepare_deliveries(
    session: Session,
    row: ReportDraft,
    actor: User,
    email_ids: list[UUID],
    send_telegram: bool,
) -> None:
    _approved(session, row)
    subject, html = _email_content(row)
    for recipient_id in email_ids:
        recipient = _manager(session, recipient_id)
        message_id = uuid5(NAMESPACE_URL, f"hr-ats/approved-report/{row.id}/{recipient.id}")
        message = EmailMessage(
            id=message_id,
            to_email=recipient.email,
            subject=subject,
            body_html=html,
            created_by=actor.id,
            message_id=f"<{message_id}.approved-report@hr-ats.invalid>",
            status=EmailStatus.queued,
            scheduled_for=datetime.now(UTC),
        )
        session.add(message)
        session.flush()
        session.add(
            ReportDelivery(
                report_id=row.id,
                channel="email",
                recipient_id=recipient.id,
                status="queued",
                email_message_id=message.id,
            )
        )
    if send_telegram:
        delivery = ReportDelivery(report_id=row.id, channel="telegram", status="queued")
        _queue_telegram(session, row, delivery)
        session.add(delivery)
    session.flush()


def dispatch_deliveries(session: Session, report_id: UUID) -> None:
    from app.workers.email import send_email_message
    from app.workers.integration_webhooks import deliver_integration_webhooks

    deliveries = list(
        session.scalars(
            select(ReportDelivery).where(
                ReportDelivery.report_id == report_id,
                ReportDelivery.status == "queued",
            )
        )
    )
    telegram = False
    for delivery in deliveries:
        if delivery.channel == "telegram":
            telegram = True
            continue
        message = session.get(EmailMessage, delivery.email_message_id)
        if message is None or message.scheduled_for is None or message.message_id is None:
            continue
        try:
            send_email_message.apply_async(
                args=[
                    str(message.id),
                    message.message_id,
                    message.scheduled_for.isoformat(),
                ]
            )
        except Exception:
            session.rollback()
            session.refresh(message, with_for_update=True)
            if message.status == EmailStatus.queued:
                message.status = EmailStatus.failed
                message.scheduled_for = None
                delivery.status = "failed"
                delivery.last_error_code = "REPORT_QUEUE_UNAVAILABLE"
                session.commit()
    if telegram:
        try:
            deliver_integration_webhooks.delay()
        except Exception:
            # Outbox is already durable; the regular worker may still recover it.
            pass


def validate_email(session: Session, message: EmailMessage) -> bool:
    delivery = session.scalar(
        select(ReportDelivery).where(
            ReportDelivery.email_message_id == message.id,
        )
    )
    if delivery is None:
        return False
    row = session.get_one(ReportDraft, delivery.report_id)
    _approved(session, row)
    recipient = _manager(session, delivery.recipient_id)
    subject, html = _email_content(row)
    if (
        delivery.channel != "email"
        or message.id != uuid5(NAMESPACE_URL, f"hr-ats/approved-report/{row.id}/{recipient.id}")
        or message.message_id != f"<{message.id}.approved-report@hr-ats.invalid>"
        or message.to_email != recipient.email
        or message.created_by != row.approved_by
        or message.subject != subject
        or message.body_html != html
    ):
        raise AppError("REPORT_DELIVERY_INVALID", "Bản gửi không khớp báo cáo đã duyệt.", 409)
    return True


def email_outcome(session: Session, message: EmailMessage) -> None:
    delivery = session.scalar(
        select(ReportDelivery).where(
            ReportDelivery.email_message_id == message.id,
        )
    )
    if delivery is None:
        return
    if message.status == EmailStatus.sent:
        delivery.status, delivery.sent_at = "sent", message.sent_at
        delivery.last_error_code = None
    elif message.status == EmailStatus.failed:
        delivery.status = "queued" if message.scheduled_for else "failed"
        delivery.last_error_code = "REPORT_EMAIL_FAILED"
    else:
        delivery.status = "queued"


def retry_delivery(
    session: Session,
    actor: User,
    row: ReportDraft,
    delivery_id: UUID,
) -> None:
    _manager(session, actor.id)
    _approved(session, row)
    hint = session.get(ReportDelivery, delivery_id)
    if hint is None or hint.report_id != row.id:
        raise AppError("NOT_FOUND", "Không tìm thấy lần gửi báo cáo.", 404)
    # The webhook worker holds Event -> Delivery while awaiting the HTTP result.
    # Acquire its event first so a manual retry cannot invert that lock order.
    old_event = (
        session.get(
            IntegrationEvent,
            hint.integration_event_id,
            with_for_update=True,
            populate_existing=True,
        )
        if hint.channel == "telegram" and hint.integration_event_id
        else None
    )
    # Match the SMTP worker's EmailMessage -> delivery lock order.
    message = (
        session.get(EmailMessage, hint.email_message_id, with_for_update=True)
        if hint.email_message_id
        else None
    )
    delivery = session.get_one(
        ReportDelivery, delivery_id, with_for_update=True, populate_existing=True
    )
    if delivery.status != "failed":
        raise AppError("REPORT_RETRY_UNSAFE", "Cần kiểm tra trạng thái gửi trước khi thử lại.", 409)
    if delivery.channel == "email":
        assert message is not None
        validate_email(session, message)
        message.status = EmailStatus.queued
        message.scheduled_for = datetime.now(UTC)
        message.error = None
    else:
        if old_event is not None and old_event.delivered_at is None:
            old_event.failed_at = datetime.now(UTC)
        _queue_telegram(session, row, delivery)
    delivery.status, delivery.last_error_code = "queued", None
    record_audit(
        session,
        actor_id=actor.id,
        action="report.delivery_retried",
        entity="report_delivery",
        entity_id=delivery.id,
    )


def _telegram_delivery(
    session: Session,
    actor: User,
    report_id: UUID,
    body: ReportClaim,
) -> tuple[ReportDraft, ReportDelivery]:
    _manager(session, actor.id)
    delivery = session.scalar(
        select(ReportDelivery)
        .where(
            ReportDelivery.report_id == report_id,
            ReportDelivery.channel == "telegram",
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    row = session.get(ReportDraft, report_id, populate_existing=True)
    if row is None or delivery is None:
        raise AppError("NOT_FOUND", "Không tìm thấy bản gửi báo cáo.", 404)
    _approved(session, row)
    event = session.get(IntegrationEvent, body.delivery_id)
    endpoint = session.get(WebhookEndpoint, event.endpoint_id) if event else None
    if (
        body.revision != row.approved_revision
        or event is None
        or endpoint is None
        or event.event_type != "report.approved"
        or endpoint.path != PATHS["daily-report"]
        or endpoint.enabled is not True
        or not get_settings().integration_webhooks_enabled
        or event.payload != {"report_id": str(row.id), "revision": body.revision}
        or delivery.integration_event_id != event.id
    ):
        raise AppError("REPORT_DELIVERY_INVALID", "Xác nhận gửi báo cáo không hợp lệ.", 409)
    return row, delivery


def claim(session: Session, actor: User, report_id: UUID, body: ReportClaim) -> ClaimedReport:
    row, delivery = _telegram_delivery(session, actor, report_id, body)
    if delivery.status == "sent":
        return ClaimedReport(send=False, delivered=True, revision=row.revision)
    if delivery.status != "queued":
        return ClaimedReport(send=False, delivered=False, revision=row.revision)
    message = report_message(row)
    delivery.status = "sending"
    record_audit(
        session,
        actor_id=actor.id,
        action="report.telegram_claimed",
        entity="report_delivery",
        entity_id=delivery.id,
    )
    session.commit()
    return ClaimedReport(send=True, delivered=False, revision=row.revision, message=message)


def receipt(session: Session, actor: User, report_id: UUID, body: ReportReceipt) -> bool:
    _, delivery = _telegram_delivery(session, actor, report_id, body)
    if body.outcome == "sent" and body.telegram_message_id is None:
        raise AppError("REPORT_RECEIPT_INVALID", "Xác nhận gửi báo cáo không hợp lệ.", 409)
    if delivery.status == "sent":
        return body.outcome == "sent" and delivery.telegram_message_id == body.telegram_message_id
    if delivery.status != "sending":
        return False
    delivery.status = body.outcome
    delivery.last_error_code = (
        None if body.outcome == "sent" else "REPORT_TELEGRAM_" + body.outcome.upper()
    )
    if body.outcome == "sent":
        delivery.sent_at = datetime.now(UTC)
        delivery.telegram_message_id = body.telegram_message_id
    record_audit(
        session,
        actor_id=actor.id,
        action="report.telegram_receipt",
        entity="report_delivery",
        entity_id=delivery.id,
        details={"outcome": body.outcome},
    )
    session.commit()
    return True
