from copy import deepcopy
from datetime import date, datetime, time
from math import isfinite
from typing import Any, Literal
from uuid import UUID
from zoneinfo import ZoneInfo

from sqlalchemy import and_, exists, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.logging import redact, sensitive_key
from app.core.permissions import authorize
from app.models.activity import Activity
from app.models.applications import Application
from app.models.candidates import Candidate
from app.models.enums import ActivityType, AiLevel, ApplicationStage
from app.models.jobs import Job, JobMember
from app.models.users import User, UserRole
from app.schemas.tasks import ActivityFeed, ActivityFeedItem, ActivityMeta


def _uuid_reference(key: str, value: Any) -> bool:
    # A numeric UUID segment can match the phone detector. Exempt only exact,
    # canonical v4 references in ID fields, never free text or arbitrary values.
    if not (key.endswith("_id") or key == "undo_of") or not isinstance(value, str):
        return False
    try:
        reference = UUID(value)
    except ValueError:
        return False
    return reference.version == 4 and str(reference) == value


def _safe_payload(value: Any, depth: int = 0) -> bool:
    # Free text must never be used to copy CV contents into the activity stream.
    if depth > 8:
        return False
    if isinstance(value, dict):
        return all(
            isinstance(key, str)
            and not sensitive_key(key)
            and redact(key) == key
            and key not in {"cv", "parsed_json", "education", "experiences", "skills"}
            and (_uuid_reference(key, item) or _safe_payload(item, depth + 1))
            for key, item in value.items()
        )
    if isinstance(value, list):
        return all(_safe_payload(item, depth + 1) for item in value)
    if isinstance(value, float):
        return isfinite(value)
    if isinstance(value, str):
        return redact(value) == value
    return value is None or isinstance(value, (bool, int))


def log_activity(
    session: Session,
    *,
    type: ActivityType,
    actor_id: UUID | None = None,
    job_id: UUID | None = None,
    application_id: UUID | None = None,
    candidate_id: UUID | None = None,
    payload: dict[str, Any] | None = None,
    occurred_at: datetime | None = None,
) -> Activity:
    """Append within the caller's transaction. Callers pass metadata, never CV content.

    Rejection errors intentionally contain neither the offending key nor its value.
    """
    metadata = deepcopy(payload) if payload is not None else {}
    if not isinstance(metadata, dict) or not _safe_payload(metadata):
        raise ValueError("Activity payload must contain non-sensitive JSON metadata only")
    activity = Activity(
        type=type,
        actor_id=actor_id,
        job_id=job_id,
        application_id=application_id,
        candidate_id=candidate_id,
        payload=metadata,
    )
    if occurred_at is not None:
        activity.occurred_at = occurred_at
    session.add(activity)
    session.flush()
    return activity


def _as_stage(value: Any) -> ApplicationStage | None:
    if not isinstance(value, str):
        return None
    try:
        return ApplicationStage(value)
    except ValueError:
        return None


def _as_ai_level(value: Any) -> AiLevel | None:
    if not isinstance(value, str):
        return None
    try:
        return AiLevel(value)
    except ValueError:
        return None


def extract_activity_meta(
    activity_type: ActivityType, payload: dict[str, Any] | None
) -> ActivityMeta:
    """Extract only strictly allowlisted structured fields; never return raw note text or PII."""
    data = payload if isinstance(payload, dict) else {}
    if activity_type == ActivityType.stage_changed:
        return ActivityMeta(
            from_stage=_as_stage(data.get("from_stage")),
            to_stage=_as_stage(data.get("to_stage")),
            is_undo=bool(data.get("undo_of")),
        )
    if activity_type == ActivityType.ai_feedback:
        raw_verdict = data.get("verdict")
        verdict: Literal["agree", "disagree"] | None = (
            raw_verdict if raw_verdict in ("agree", "disagree") else None
        )
        return ActivityMeta(
            verdict=verdict,
            corrected_level=_as_ai_level(data.get("corrected_level")),
        )
    if activity_type == ActivityType.ai_scored:
        return ActivityMeta(ai_level=_as_ai_level(data.get("ai_level") or data.get("level")))
    if activity_type == ActivityType.note:
        return ActivityMeta(is_merge=data.get("action") == "candidate_merged")
    return ActivityMeta()


def list_activities(
    session: Session,
    actor: User,
    *,
    job_id: UUID | None = None,
    application_id: UUID | None = None,
    actor_id: UUID | None = None,
    activity_type: ActivityType | None = None,
    from_date: date | datetime | None = None,
    to_date: date | datetime | None = None,
    mine: bool = False,
    page: int = 1,
    page_size: int = 20,
) -> ActivityFeed:
    from app.services.applications import accessible_job
    from app.services.profile import accessible_application

    authorize(actor, "jobs.create")
    tz = ZoneInfo(get_settings().tz)

    def boundary(value: date | datetime) -> datetime:
        return value if isinstance(value, datetime) else datetime.combine(value, time.min, tz)

    start = boundary(from_date) if from_date is not None else None
    end = boundary(to_date) if to_date is not None else None
    if start is not None and end is not None and start >= end:
        raise AppError("VALIDATION_ERROR", "Khoảng thời gian không hợp lệ.", 422)

    if job_id is not None:
        accessible_job(session, actor, job_id)
    if application_id is not None:
        app_row = accessible_application(session, actor, application_id)
        if job_id is not None and app_row.job_id != job_id:
            return ActivityFeed(items=[], total=0, type_counts={})

    today_vn = datetime.now(tz).date()
    eligible_candidate = and_(
        Candidate.deleted_at.is_(None),
        Candidate.merged_into_id.is_(None),
        Candidate.purged_at.is_(None),
        Candidate.purge_pending_at.is_(None),
        Candidate.expired_at.is_(None),
        Candidate.retention_until >= today_vn,
    )
    app_cand = aliased(Candidate)
    eligible_apps = (
        select(Application.id)
        .join(app_cand, app_cand.id == Application.candidate_id)
        .where(
            Application.deleted_at.is_(None),
            app_cand.deleted_at.is_(None),
            app_cand.merged_into_id.is_(None),
            app_cand.purged_at.is_(None),
            app_cand.purge_pending_at.is_(None),
            app_cand.expired_at.is_(None),
            app_cand.retention_until >= today_vn,
        )
    )

    base = (
        select(Activity)
        .outerjoin(User, User.id == Activity.actor_id)
        .outerjoin(Job, Job.id == Activity.job_id)
        .outerjoin(Candidate, Candidate.id == Activity.candidate_id)
        .where(
            Activity.deleted_at.is_(None),
            or_(Activity.application_id.is_(None), Activity.application_id.in_(eligible_apps)),
            or_(Activity.candidate_id.is_(None), eligible_candidate),
        )
    )
    if actor.role == UserRole.recruiter:
        scoped_jobs = select(Job.id).where(
            or_(
                Job.owner_id == actor.id,
                exists().where(JobMember.job_id == Job.id, JobMember.user_id == actor.id),
            )
        )
        base = base.where(
            or_(
                Activity.job_id.in_(scoped_jobs),
                and_(Activity.job_id.is_(None), Activity.actor_id == actor.id),
            )
        )
    if mine:
        base = base.where(Activity.actor_id == actor.id)
    if actor_id is not None:
        base = base.where(Activity.actor_id == actor_id)
    if job_id is not None:
        base = base.where(Activity.job_id == job_id)
    if application_id is not None:
        base = base.where(Activity.application_id == application_id)
    if start is not None:
        base = base.where(Activity.occurred_at >= start)
    if end is not None:
        base = base.where(Activity.occurred_at < end)

    count_rows = session.execute(
        base.with_only_columns(Activity.type, func.count(Activity.id)).group_by(Activity.type)
    ).all()
    type_counts: dict[str, int] = {row[0].value: int(row[1]) for row in count_rows}
    if activity_type is not None:
        total = type_counts.get(activity_type.value, 0)
        filtered = base.where(Activity.type == activity_type)
    else:
        total = sum(type_counts.values())
        filtered = base

    rows = session.execute(
        filtered.with_only_columns(
            Activity,
            User.full_name,
            Job.title,
            Candidate.full_name,
        )
        .order_by(Activity.occurred_at.desc(), Activity.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [
        ActivityFeedItem(
            id=act.id,
            type=act.type,
            occurred_at=act.occurred_at,
            actor_id=act.actor_id,
            actor_name=actor_name,
            job_id=act.job_id,
            job_title=job_title,
            application_id=act.application_id,
            candidate_name=(cand_name.strip() if cand_name else None),
            meta=extract_activity_meta(act.type, act.payload),
        )
        for act, actor_name, job_title, cand_name in rows
    ]
    return ActivityFeed(items=items, total=total, type_counts=type_counts)
