"""Human-maintained interview, offer and placement records."""

from datetime import date, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.mixins import RecordMixin, SoftDeleteMixin


class Interview(RecordMixin, SoftDeleteMixin, Base):
    __tablename__ = "interviews"
    __table_args__ = (
        CheckConstraint("round > 0", name="ck_interviews_round"),
        CheckConstraint("duration_minutes BETWEEN 1 AND 1440", name="ck_interviews_duration"),
        CheckConstraint(
            "result IN ('pending', 'pass', 'fail', 'no_show')", name="ck_interviews_result"
        ),
        CheckConstraint("jsonb_typeof(interviewers) = 'array'", name="ck_interviews_interviewers"),
        CheckConstraint(
            "calendar_revision >= 0 AND calendar_synced_revision >= 0 "
            "AND calendar_synced_revision <= calendar_revision",
            name="ck_interviews_calendar_revision",
        ),
    )

    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    round: Mapped[int]
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    duration_minutes: Mapped[int]
    location_or_link: Mapped[str | None] = mapped_column(Text)
    interviewers: Mapped[list[str] | None] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )
    result: Mapped[str] = mapped_column(String(10), server_default=text("'pending'"))
    feedback: Mapped[str | None] = mapped_column(Text)
    calendar_revision: Mapped[int] = mapped_column(server_default=text("0"))
    calendar_synced_revision: Mapped[int] = mapped_column(server_default=text("0"))
    calendar_meeting_url: Mapped[str | None] = mapped_column(String(200))


class Offer(RecordMixin, SoftDeleteMixin, Base):
    __tablename__ = "offers"
    __table_args__ = (
        CheckConstraint("salary >= 0", name="ck_offers_salary"),
        CheckConstraint(
            "status IN ('draft', 'sent', 'accepted', 'declined')", name="ck_offers_status"
        ),
        CheckConstraint(
            "(status = 'draft' AND sent_at IS NULL) OR (status <> 'draft' AND sent_at IS NOT NULL)",
            name="ck_offers_sent_at",
        ),
    )

    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    salary: Mapped[int | None]
    start_date: Mapped[date | None]
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(8), server_default=text("'draft'"))
    notes: Mapped[str | None] = mapped_column(Text)


class Placement(RecordMixin, SoftDeleteMixin, Base):
    __tablename__ = "placements"
    __table_args__ = (
        UniqueConstraint("application_id", name="uq_placements_application"),
        CheckConstraint("fee_amount >= 0", name="ck_placements_fee"),
        CheckConstraint("guarantee_until >= start_date", name="ck_placements_guarantee"),
        CheckConstraint(
            "status IN ('active', 'left_in_guarantee', 'completed')", name="ck_placements_status"
        ),
    )

    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"))
    start_date: Mapped[date]
    fee_amount: Mapped[int | None]
    guarantee_until: Mapped[date | None]
    status: Mapped[str] = mapped_column(String(17), server_default=text("'active'"))


class InterviewScorecard(RecordMixin, SoftDeleteMixin, Base):
    __tablename__ = "interview_scorecards"
    __table_args__ = (
        UniqueConstraint("interview_id", "reviewer_id", name="uq_scorecard_interview_reviewer"),
        CheckConstraint(
            "recommendation IN ('strong_yes', 'yes', 'neutral', 'no', 'strong_no')",
            name="ck_interview_scorecards_recommendation",
        ),
        CheckConstraint(
            "overall_score BETWEEN 1 AND 5",
            name="ck_interview_scorecards_overall_score",
        ),
        CheckConstraint(
            "criteria_scores IS NULL OR jsonb_typeof(criteria_scores) = 'array'",
            name="ck_interview_scorecards_criteria",
        ),
    )

    interview_id: Mapped[UUID] = mapped_column(
        ForeignKey("interviews.id", ondelete="CASCADE"), index=True
    )
    reviewer_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    recommendation: Mapped[str] = mapped_column(String(16))
    overall_score: Mapped[int] = mapped_column(Integer)
    criteria_scores: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSONB, server_default=text("'[]'::jsonb")
    )
    strengths: Mapped[str | None] = mapped_column(Text)
    concerns: Mapped[str | None] = mapped_column(Text)
