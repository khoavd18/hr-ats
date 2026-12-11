"""Minimal calendar projection. Only ATS-owned events can be acknowledged."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.models import Application, IntegrationEvent, Interview, User, WebhookEndpoint
from app.schemas.calendar import CalendarReceipt, CalendarSnapshot, CalendarState, CalendarStatus
from app.services.applications import accessible_job, eligible_candidate
from app.services.audit import record_audit
from app.services.integration_events import PATHS, queue_notification


def calendar_enabled(session: Session) -> bool:
    return (
        get_settings().integration_webhooks_enabled
        and session.scalar(
            select(WebhookEndpoint.enabled).where(WebhookEndpoint.path == PATHS["calendar"])
        )
        is True
    )


def authorized_interview(
    session: Session, actor: User, interview_id: UUID, *, lock: bool = False, for_sync: bool = False
) -> Interview:
    row = session.get(Interview, interview_id, with_for_update=lock)
    application = session.get(Application, row.application_id) if row else None
    if row is None or application is None:
        raise AppError("NOT_FOUND", "Không tìm thấy lịch phỏng vấn.", 404)
    # Retain cancelled rows so a service can remove the matching Google event.
    accessible_job(session, actor, application.job_id)
    if not for_sync and _cancelled_application(session, application):
        raise AppError("NOT_FOUND", "Không tìm thấy lịch phỏng vấn.", 404)
    return row


def _cancelled_application(session: Session, application: Application) -> bool:
    if application.deleted_at is not None:
        return True
    try:
        candidate = eligible_candidate(session, application.candidate_id)
    except AppError as exc:
        if exc.status == 404:
            return True
        raise
    return candidate.purge_pending_at is not None


def queue_calendar(
    session: Session, row: Interview, *, advance: bool = True, allow_disabled: bool = False
) -> UUID | None:
    if advance:
        row.calendar_revision = (row.calendar_revision or 0) + 1
    elif row.calendar_revision == 0:
        row.calendar_revision = 1
    session.flush()
    return queue_notification(
        session,
        "interview.calendar_changed",
        uuid4(),
        {"interview_id": str(row.id), "revision": row.calendar_revision},
        datetime.now(UTC),
        allow_disabled=allow_disabled,
    )


def freeze_calendars(session: Session, candidate_ids: list[UUID]) -> None:
    """Clear links with the freeze; retain deletion work even while W3 is paused."""
    if not candidate_ids:
        return
    rows = session.scalars(
        select(Interview)
        .join(Application, Interview.application_id == Application.id)
        .where(Application.candidate_id.in_(candidate_ids))
        .order_by(Interview.id)
        .with_for_update(of=Interview)
        .execution_options(populate_existing=True)
    )
    for row in rows:
        row.calendar_meeting_url = None
        queue_calendar(session, row, allow_disabled=True)


def snapshot(session: Session, actor: User, interview_id: UUID) -> CalendarSnapshot:
    row = authorized_interview(session, actor, interview_id, for_sync=True)
    if not calendar_enabled(session):
        raise AppError("INTEGRATION_DISABLED", "Chưa bật đồng bộ Google Calendar.", 409)
    application = session.get(Application, row.application_id)
    assert application is not None
    return CalendarSnapshot(
        interview_id=row.id,
        application_id=row.application_id,
        revision=max(row.calendar_revision, 1),
        cancelled=row.deleted_at is not None or _cancelled_application(session, application),
        round=row.round,
        start=row.scheduled_at,
        end=row.scheduled_at + timedelta(minutes=row.duration_minutes),
        google_event_id="ats" + row.id.hex,
        application_path=f"/applications/{row.application_id}",
    )


def receive(session: Session, actor: User, interview_id: UUID, body: CalendarReceipt) -> bool:
    row = authorized_interview(session, actor, interview_id, lock=True, for_sync=True)
    event = session.get(IntegrationEvent, body.delivery_id)
    endpoint = session.get(WebhookEndpoint, event.endpoint_id) if event else None
    requested_revision = event.payload.get("revision") if event else None
    if (
        not calendar_enabled(session)
        or event is None
        or endpoint is None
        or endpoint.path != PATHS["calendar"]
        or event.event_type != "interview.calendar_changed"
        or event.payload.get("interview_id") != str(row.id)
        or body.google_event_id != "ats" + row.id.hex
        or not isinstance(requested_revision, int)
        or body.revision < requested_revision
    ):
        raise AppError("INVALID_CALENDAR_RECEIPT", "Xác nhận đồng bộ lịch không hợp lệ.", 409)
    if body.revision != row.calendar_revision:
        return False
    application = session.get_one(Application, row.application_id)
    cancelled = row.deleted_at is not None or _cancelled_application(session, application)
    if body.cancelled != cancelled:
        return False
    if cancelled and body.meeting_url is not None:
        raise AppError("INVALID_CALENDAR_RECEIPT", "Xác nhận đồng bộ lịch không hợp lệ.", 409)
    if row.calendar_synced_revision == body.revision:
        if cancelled and row.calendar_meeting_url is not None:
            row.calendar_meeting_url = None
            session.commit()
        return True
    row.calendar_synced_revision = body.revision
    row.calendar_meeting_url = None if cancelled else body.meeting_url
    record_audit(
        session,
        actor_id=actor.id,
        action="interview.calendar_synced",
        entity="interview",
        entity_id=row.id,
    )
    session.commit()
    return True


def status(session: Session, actor: User, interview_id: UUID) -> CalendarStatus:
    row = authorized_interview(session, actor, interview_id)
    state: CalendarState = "disabled"
    if calendar_enabled(session):
        if row.calendar_revision and row.calendar_synced_revision == row.calendar_revision:
            state = "synced"
        else:
            event = session.scalar(
                select(IntegrationEvent)
                .where(
                    IntegrationEvent.event_type == "interview.calendar_changed",
                    IntegrationEvent.payload["interview_id"].astext == str(row.id),
                    IntegrationEvent.payload["revision"].as_integer() == row.calendar_revision,
                )
                .order_by(IntegrationEvent.created_at.desc(), IntegrationEvent.id.desc())
                .limit(1)
            )
            state = (
                "not_synced"
                if event is None
                else ("failed" if event.failed_at is not None or event.attempts else "pending")
            )
    return CalendarStatus(
        status=state, meeting_url=row.calendar_meeting_url, revision=row.calendar_revision
    )


def retry(session: Session, actor: User, interview_id: UUID) -> CalendarStatus:
    row = authorized_interview(session, actor, interview_id, lock=True)
    if not calendar_enabled(session):
        raise AppError("INTEGRATION_DISABLED", "Chưa bật đồng bộ Google Calendar.", 409)
    if status(session, actor, interview_id).status == "pending":
        return status(session, actor, interview_id)
    queue_calendar(session, row)
    record_audit(
        session,
        actor_id=actor.id,
        action="interview.calendar_retry",
        entity="interview",
        entity_id=row.id,
    )
    session.commit()
    return status(session, actor, interview_id)
