"""Human actions only; business records and pipeline history share a transaction."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event, Timezone
from pydantic import ValidationError
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models.applications import Application
from app.models.candidates import Candidate
from app.models.enums import ActivityType, ApplicationStage
from app.models.jobs import Job, JobMember
from app.models.recruitment import Interview, InterviewScorecard, Offer, Placement
from app.models.users import User, UserRole
from app.schemas.recruitment import (
    InterviewCreate,
    InterviewList,
    InterviewListItem,
    InterviewPatch,
    InterviewRead,
    InterviewResult,
    OfferCreate,
    OfferPatch,
    OfferRead,
    PlacementCreate,
    PlacementPatch,
    PlacementRead,
    RecruitmentRecords,
)
from app.services import pipeline
from app.services.activity import log_activity
from app.services.applications import accessible_job, eligible_candidate
from app.services.audit import record_audit
from app.services.calendar_sync import queue_calendar
from app.services.integration_events import queue_notification
from app.services.ranking import visible_applications

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")


def records(session: Session, application_id: UUID) -> RecruitmentRecords:
    """Internal only: caller must have authorized the application."""
    interviews = session.scalars(
        select(Interview)
        .where(Interview.application_id == application_id, Interview.deleted_at.is_(None))
        .order_by(Interview.scheduled_at, Interview.id)
    )
    offers = session.scalars(
        select(Offer)
        .where(Offer.application_id == application_id, Offer.deleted_at.is_(None))
        .order_by(Offer.created_at.desc(), Offer.id)
    )
    placement = session.scalar(
        select(Placement).where(
            Placement.application_id == application_id, Placement.deleted_at.is_(None)
        )
    )
    return RecruitmentRecords(
        interviews=[InterviewRead.model_validate(row) for row in interviews],
        offers=[OfferRead.model_validate(row) for row in offers],
        placement=PlacementRead.model_validate(placement) if placement else None,
    )


def _record[Record: (Interview, Offer, Placement)](
    session: Session, actor: User, model: type[Record], record_id: UUID
) -> Record:
    row = session.get(model, record_id)
    if row is None or row.deleted_at is not None:
        raise AppError("NOT_FOUND", "Không tìm thấy dữ liệu.", 404)
    application = session.get(Application, row.application_id)
    if application is None or application.deleted_at is not None:
        raise AppError("NOT_FOUND", "Không tìm thấy hồ sơ ứng tuyển.", 404)
    accessible_job(session, actor, application.job_id)
    eligible_candidate(session, application.candidate_id)
    return row


def _locked_record[Record: (Interview, Offer, Placement)](
    session: Session, actor: User, model: type[Record], record_id: UUID
) -> Record:
    row = _record(session, actor, model, record_id)
    pipeline.locked_application(session, actor, row.application_id)
    # The application lock serializes every recruitment write, including concurrent PATCHes.
    session.refresh(row)
    if row.deleted_at is not None:
        raise AppError("NOT_FOUND", "Không tìm thấy dữ liệu.", 404)
    return row


def _advance(session: Session, actor: User, application: Application, target: ApplicationStage):
    if application.stage == target:
        return
    predecessor = {
        ApplicationStage.interview: ApplicationStage.submitted,
        ApplicationStage.offer: ApplicationStage.interview,
        ApplicationStage.hired: ApplicationStage.offer,
    }[target]
    if application.stage != predecessor:
        raise AppError("INVALID_STAGE_TRANSITION", "Hãy chuyển hồ sơ đến bước trước đó trước.", 409)
    pipeline.move(session, actor, application.id, target, commit=False)


def create_interview(
    session: Session, actor: User, application_id: UUID, body: InterviewCreate
) -> InterviewRead:
    with session.begin_nested():
        application = pipeline.locked_application(session, actor, application_id)
        _advance(session, actor, application, ApplicationStage.interview)
        row = Interview(application_id=application.id, **body.model_dump())
        session.add(row)
        session.flush()
        queue_calendar(session, row)
        log_activity(
            session,
            type=ActivityType.interview_scheduled,
            actor_id=actor.id,
            job_id=application.job_id,
            application_id=application.id,
            candidate_id=application.candidate_id,
            payload={"interview_id": str(row.id)},
        )
        notify_interview(session, row, "interview.scheduled", datetime.now(UTC), row.id)
        snapshot = InterviewRead.model_validate(row)
    session.commit()
    return snapshot


def patch_interview(
    session: Session, actor: User, interview_id: UUID, body: InterviewPatch
) -> InterviewRead:
    with session.begin_nested():
        row = _locked_record(session, actor, Interview, interview_id)
        old_time = row.scheduled_at
        old_calendar = (row.scheduled_at, row.duration_minutes, row.round)
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(row, key, value)
        session.flush()
        if old_calendar != (row.scheduled_at, row.duration_minutes, row.round):
            queue_calendar(session, row)
        if row.scheduled_at != old_time and row.result == "pending":
            now = datetime.now(UTC)
            notify_interview(session, row, "interview.scheduled", now, uuid4())
        snapshot = InterviewRead.model_validate(row)
    session.commit()
    return snapshot


def notify_interview(
    session: Session, row: Interview, event_type: str, now: datetime, key: UUID
) -> None:
    queue_notification(
        session,
        event_type,
        key,
        {
            "application_id": str(row.application_id),
            "scheduled_epoch": int(row.scheduled_at.timestamp()),
        },
        now,
    )


def cancel_interview(session: Session, actor: User, interview_id: UUID) -> None:
    with session.begin_nested():
        row = _locked_record(session, actor, Interview, interview_id)
        if row.result != "pending":
            raise AppError("INTERVIEW_ALREADY_COMPLETED", "Lịch đã có kết quả phỏng vấn.", 409)
        now = datetime.now(UTC)
        row.deleted_at = now
        queue_calendar(session, row)
        record_audit(
            session,
            actor_id=actor.id,
            action="interview.cancelled",
            entity="interview",
            entity_id=row.id,
        )
        notify_interview(session, row, "interview.cancelled", now, row.id)
    session.commit()


def _offer_sent(session: Session, actor: User, application: Application, row: Offer):
    _advance(session, actor, application, ApplicationStage.offer)
    row.status = "sent"
    row.sent_at = datetime.now(UTC)
    session.flush()
    log_activity(
        session,
        type=ActivityType.offer_made,
        actor_id=actor.id,
        job_id=application.job_id,
        application_id=application.id,
        candidate_id=application.candidate_id,
        payload={"offer_id": str(row.id)},
    )


def create_offer(
    session: Session, actor: User, application_id: UUID, body: OfferCreate
) -> OfferRead:
    with session.begin_nested():
        application = pipeline.locked_application(session, actor, application_id)
        row = Offer(application_id=application.id, **body.model_dump())
        session.add(row)
        # sent_at must be set before flushing the row's sent-status CHECK.
        if row.status == "sent":
            row.sent_at = datetime.now(UTC)
        session.flush()
        if row.status == "sent":
            _offer_sent(session, actor, application, row)
        snapshot = OfferRead.model_validate(row)
    session.commit()
    return snapshot


def patch_offer(session: Session, actor: User, offer_id: UUID, body: OfferPatch) -> OfferRead:
    with session.begin_nested():
        row = _locked_record(session, actor, Offer, offer_id)
        previous = row.status
        target = body.status or previous
        transitions = {"draft": {"sent"}, "sent": {"accepted", "declined"}}
        if target != previous and target not in transitions.get(previous, set()):
            raise AppError("INVALID_OFFER_STATUS", "Không thể đổi trạng thái offer này.", 409)
        # Move before modifying the row so pipeline's savepoint cannot flush invalid sent_at.
        if previous == "draft" and target == "sent":
            application = pipeline.locked_application(session, actor, row.application_id)
            _offer_sent(session, actor, application, row)
        for key, value in body.model_dump(exclude_unset=True).items():
            setattr(row, key, value)
        session.flush()
        snapshot = OfferRead.model_validate(row)
    session.commit()
    return snapshot


def create_placement(
    session: Session, actor: User, application_id: UUID, body: PlacementCreate
) -> PlacementRead:
    with session.begin_nested():
        application = pipeline.locked_application(session, actor, application_id)
        if session.scalar(select(Placement.id).where(Placement.application_id == application.id)):
            raise AppError("PLACEMENT_EXISTS", "Hồ sơ đã có bản ghi nhận việc.", 409)
        _advance(session, actor, application, ApplicationStage.hired)
        row = Placement(application_id=application.id, **body.model_dump())
        session.add(row)
        session.flush()
        snapshot = PlacementRead.model_validate(row)
    session.commit()
    return snapshot


def patch_placement(
    session: Session, actor: User, placement_id: UUID, body: PlacementPatch
) -> PlacementRead:
    with session.begin_nested():
        row = _locked_record(session, actor, Placement, placement_id)
        values = body.model_dump(exclude_unset=True)
        try:
            PlacementCreate(
                start_date=values.get("start_date", row.start_date),
                fee_amount=values.get("fee_amount", row.fee_amount),
                guarantee_until=values.get("guarantee_until", row.guarantee_until),
            )
        except ValidationError:
            raise AppError(
                "VALIDATION_ERROR", "Hạn bảo hành phải từ ngày nhận việc.", 422
            ) from None
        for key, value in values.items():
            setattr(row, key, value)
        session.flush()
        snapshot = PlacementRead.model_validate(row)
    session.commit()
    return snapshot


@dataclass(frozen=True)
class InterviewSlot:
    interview_id: UUID
    start: datetime
    end: datetime
    owner_id: UUID
    candidate_id: UUID
    interviewers: frozenset[str]
    result: str


def _normalize_interviewers(names: Sequence[str] | None) -> frozenset[str]:
    if not names:
        return frozenset()
    normalized = (" ".join(name.casefold().split()) for name in names if name)
    return frozenset(name for name in normalized if name)


def detect_interview_conflicts(slots: Sequence[InterviewSlot]) -> set[UUID]:
    """Return IDs of pending interviews whose [start, end) overlaps on a shared participant."""
    pending = sorted(
        (slot for slot in slots if slot.result == "pending" and slot.end > slot.start),
        key=lambda slot: (slot.start, slot.end, str(slot.interview_id)),
    )
    conflicting: set[UUID] = set()
    for idx, current in enumerate(pending):
        for other in pending[idx + 1 :]:
            if other.start >= current.end:
                break
            if (
                current.owner_id == other.owner_id
                or current.candidate_id == other.candidate_id
                or bool(current.interviewers & other.interviewers)
            ):
                conflicting.add(current.interview_id)
                conflicting.add(other.interview_id)
    return conflicting


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_interviews(
    session: Session,
    actor: User,
    from_date: date | datetime | None,
    to_date: date | datetime | None,
    mine: bool,
    page: int,
    page_size: int,
    *,
    job_id: UUID | None = None,
    result: InterviewResult | None = None,
    q: str | None = None,
) -> InterviewList:
    def boundary(value: date | datetime) -> datetime:
        return value if isinstance(value, datetime) else datetime.combine(value, time.min, VIETNAM)

    start = boundary(from_date) if from_date is not None else None
    end = boundary(to_date) if to_date is not None else None
    if start and end and start >= end:
        raise AppError("VALIDATION_ERROR", "Khoảng thời gian không hợp lệ.", 422)

    scoped = (
        visible_applications()
        .join(Job, Job.id == Application.job_id)
        .join(Interview, Interview.application_id == Application.id)
        .join(User, User.id == Application.owner_id)
        .where(Interview.deleted_at.is_(None))
    )
    if actor.role == UserRole.recruiter:
        member = exists().where(JobMember.job_id == Job.id, JobMember.user_id == actor.id)
        scoped = scoped.where(or_(Job.owner_id == actor.id, member))

    filtered = scoped
    if mine:
        filtered = filtered.where(Application.owner_id == actor.id)
    if job_id is not None:
        filtered = filtered.where(Application.job_id == job_id)
    if result is not None:
        filtered = filtered.where(Interview.result == result)
    if q is not None and q.strip():
        needle = f"%{_escape_like(q.strip())}%"
        filtered = filtered.where(
            or_(
                Candidate.full_name.ilike(needle, escape="\\"),
                Job.title.ilike(needle, escape="\\"),
            )
        )
    if start:
        filtered = filtered.where(Interview.scheduled_at >= start)
    if end:
        filtered = filtered.where(Interview.scheduled_at < end)

    total = (
        session.scalar(
            select(func.count()).select_from(filtered.with_only_columns(Interview.id).subquery())
        )
        or 0
    )
    page_rows = session.execute(
        filtered.with_only_columns(
            Interview,
            Candidate.full_name,
            Application.candidate_id,
            Job.id,
            Job.title,
            Application.owner_id,
            User.full_name,
        )
        .order_by(Interview.scheduled_at, Interview.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    interview_ids = [row[0].id for row in page_rows]
    scorecard_counts: dict[UUID, int] = {}
    if interview_ids:
        scorecard_counts = {
            row[0]: int(row[1])
            for row in session.execute(
                select(InterviewScorecard.interview_id, func.count(InterviewScorecard.id))
                .where(
                    InterviewScorecard.interview_id.in_(interview_ids),
                    InterviewScorecard.deleted_at.is_(None),
                )
                .group_by(InterviewScorecard.interview_id)
            ).all()
        }

    pending_rows = [row for row in page_rows if row[0].result == "pending"]
    conflicting_ids: set[UUID] = set()
    if pending_rows:
        min_start = min(row[0].scheduled_at for row in pending_rows) - timedelta(hours=24)
        max_end = max(
            row[0].scheduled_at + timedelta(minutes=row[0].duration_minutes) for row in pending_rows
        )
        window_rows = session.execute(
            scoped.with_only_columns(
                Interview.id,
                Interview.scheduled_at,
                Interview.duration_minutes,
                Application.owner_id,
                Application.candidate_id,
                Interview.interviewers,
                Interview.result,
            ).where(
                Interview.result == "pending",
                Interview.scheduled_at >= min_start,
                Interview.scheduled_at < max_end,
            )
        ).all()
        slots = [
            InterviewSlot(
                interview_id=w[0],
                start=w[1],
                end=w[1] + timedelta(minutes=w[2]),
                owner_id=w[3],
                candidate_id=w[4],
                interviewers=_normalize_interviewers(w[5]),
                result=w[6],
            )
            for w in window_rows
        ]
        conflicting_ids = detect_interview_conflicts(slots)

    items: list[InterviewListItem] = []
    for row in page_rows:
        interview, cand_name, _cand_id, row_job_id, row_job_title, row_owner_id, owner_name = row
        base = InterviewRead.model_validate(interview)
        items.append(
            InterviewListItem(
                **base.model_dump(),
                candidate_name=(cand_name or "").strip() or "Chưa xác định",
                job_id=row_job_id,
                job_title=row_job_title,
                owner_id=row_owner_id,
                owner_name=owner_name,
                scorecard_count=scorecard_counts.get(interview.id, 0),
                calendar_meeting_url=interview.calendar_meeting_url,
                has_conflict=interview.id in conflicting_ids,
            )
        )
    conflict_count = sum(1 for item in items if item.has_conflict)
    return InterviewList(items=items, total=total, conflict_count=conflict_count)


def calendar_file(session: Session, actor: User, interview_id: UUID) -> bytes:
    row = _record(session, actor, Interview, interview_id)
    start = row.scheduled_at.astimezone(VIETNAM)
    end = start + timedelta(minutes=row.duration_minutes)
    calendar = Calendar()
    calendar.add("prodid", "-//hr-ats//Lich phong van//VI")
    calendar.add("version", "2.0")
    calendar.add_component(
        Timezone.from_tzinfo(
            VIETNAM, first_date=start.date(), last_date=end.date() + timedelta(days=1)
        )
    )
    event = Event()
    event.add("uid", f"{row.id}@hr-ats.invalid")
    event.add("dtstamp", row.updated_at.astimezone(UTC))
    event.add("dtstart", start)
    event.add("dtend", end)
    event.add("summary", f"Phỏng vấn · Vòng {row.round}")
    if row.location_or_link:
        event.add("location", row.location_or_link)
    # No CV, candidate contacts, feedback, attendees or email dispatch in calendar export.
    calendar.add_component(event)
    return calendar.to_ical()
