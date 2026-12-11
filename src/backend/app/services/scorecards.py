"""Structured per-reviewer interview scorecards (1-5 rubric, atomic upsert)."""

from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core import security
from app.models.recruitment import Interview, InterviewScorecard
from app.models.users import User
from app.schemas.recruitment import (
    ScorecardCriterion,
    ScorecardList,
    ScorecardRead,
    ScorecardUpsert,
)
from app.services import recruitment
from app.services.audit import record_audit


def _to_read(row: InterviewScorecard, reviewer_name: str, actor_id: UUID) -> ScorecardRead:
    return ScorecardRead(
        id=row.id,
        interview_id=row.interview_id,
        reviewer_id=row.reviewer_id,
        reviewer_name=reviewer_name,
        recommendation=row.recommendation,  # type: ignore[arg-type]
        overall_score=row.overall_score,
        criteria_scores=[
            ScorecardCriterion.model_validate(item) for item in (row.criteria_scores or [])
        ],
        strengths=row.strengths,
        concerns=row.concerns,
        is_mine=row.reviewer_id == actor_id,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def list_scorecards(session: Session, actor: User, interview_id: UUID) -> ScorecardList:
    recruitment._record(session, actor, Interview, interview_id)
    rows = session.execute(
        select(InterviewScorecard, User.full_name)
        .join(User, User.id == InterviewScorecard.reviewer_id)
        .where(
            InterviewScorecard.interview_id == interview_id,
            InterviewScorecard.deleted_at.is_(None),
        )
        .order_by(InterviewScorecard.updated_at.desc(), InterviewScorecard.id)
    ).all()
    items = [_to_read(card, name, actor.id) for card, name in rows]
    avg = round(sum(item.overall_score for item in items) / len(items), 2) if items else None
    return ScorecardList(items=items, average_score=avg, total=len(items))


def upsert_my_scorecard(
    session: Session,
    actor: User,
    interview_id: UUID,
    body: ScorecardUpsert,
    *,
    ip_address: str | None = None,
) -> ScorecardRead:
    with session.begin_nested():
        recruitment._locked_record(session, actor, Interview, interview_id)
        now = security.utcnow()
        criteria_payload = [item.model_dump() for item in body.criteria_scores]
        stmt = insert(InterviewScorecard).values(
            id=uuid4(),
            interview_id=interview_id,
            reviewer_id=actor.id,
            recommendation=body.recommendation,
            overall_score=body.overall_score,
            criteria_scores=criteria_payload,
            strengths=body.strengths,
            concerns=body.concerns,
            created_at=now,
            updated_at=now,
            deleted_at=None,
        )
        saved = session.scalars(
            select(InterviewScorecard)
            .from_statement(
                stmt.on_conflict_do_update(
                    constraint="uq_scorecard_interview_reviewer",
                    set_={
                        "recommendation": stmt.excluded.recommendation,
                        "overall_score": stmt.excluded.overall_score,
                        "criteria_scores": stmt.excluded.criteria_scores,
                        "strengths": stmt.excluded.strengths,
                        "concerns": stmt.excluded.concerns,
                        "updated_at": now,
                        "deleted_at": None,
                    },
                ).returning(InterviewScorecard)
            )
            .execution_options(populate_existing=True)
        ).one()
        record_audit(
            session,
            actor_id=actor.id,
            action="interview.scorecard_saved",
            entity="interview",
            entity_id=interview_id,
            ip=ip_address,
            details={
                "recommendation": body.recommendation,
                "overall_score": body.overall_score,
                "criteria_count": len(criteria_payload),
            },
        )
        snapshot = _to_read(saved, actor.full_name, actor.id)
    session.commit()
    return snapshot
