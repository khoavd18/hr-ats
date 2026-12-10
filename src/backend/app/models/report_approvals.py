"""Frozen aggregate report drafts and independently retriable delivery receipts."""

from datetime import date, datetime
from uuid import UUID, uuid4

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

SNAPSHOT_KEYS = (
    "new_cvs",
    "screened",
    "submitted",
    "interviews",
    "offers",
    "placements",
    "overdue_jobs",
)
SNAPSHOT_CHECK = (
    "jsonb_typeof(snapshot) = 'object' AND "
    "snapshot ?& ARRAY['new_cvs','screened','submitted','interviews',"
    "'offers','placements','overdue_jobs'] AND "
    "(snapshot - ARRAY['new_cvs','screened','submitted','interviews',"
    "'offers','placements','overdue_jobs']) = '{}'::jsonb AND "
    + " AND ".join(
        f"(jsonb_typeof(snapshot->'{key}') = 'number' AND (snapshot->>'{key}') ~ '^[0-9]+$')"
        for key in SNAPSHOT_KEYS
    )
)


class ReportDraft(Base):
    __tablename__ = "report_drafts"
    __table_args__ = (
        UniqueConstraint("kind", "from_date", "to_date", name="uq_report_draft_period"),
        CheckConstraint("kind IN ('daily','weekly')", name="ck_report_draft_kind"),
        CheckConstraint("to_date > from_date", name="ck_report_draft_period"),
        CheckConstraint("definition_status = 'draft'", name="ck_report_draft_definition"),
        CheckConstraint(
            "status IN ('pending','generating','ready','failed','approved')",
            name="ck_report_draft_status",
        ),
        CheckConstraint("revision >= 1", name="ck_report_draft_revision"),
        CheckConstraint(SNAPSHOT_CHECK, name="ck_report_draft_snapshot"),
        CheckConstraint(
            "(status = 'approved' AND approved_at IS NOT NULL "
            "AND approved_revision = revision AND text IS NOT NULL) OR "
            "(status <> 'approved' AND approved_at IS NULL "
            "AND approved_revision IS NULL AND approved_by IS NULL)",
            name="ck_report_draft_approval",
        ),
        Index("ix_report_draft_created", "created_at", "id"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
    kind: Mapped[str] = mapped_column(String(10))
    from_date: Mapped[date]
    to_date: Mapped[date]
    as_of: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    snapshot: Mapped[dict[str, int]] = mapped_column(JSONB)
    definition_status: Mapped[str] = mapped_column(String(10), server_default=text("'draft'"))
    status: Mapped[str] = mapped_column(String(12), server_default=text("'pending'"))
    revision: Mapped[int] = mapped_column(server_default=text("1"))
    text: Mapped[str | None] = mapped_column(Text)
    ai_text: Mapped[str | None] = mapped_column(Text)
    ai_model: Mapped[str | None] = mapped_column(String(200))
    ai_prompt_version: Mapped[str | None] = mapped_column(String(100))
    created_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    approved_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    approved_revision: Mapped[int | None]


class ReportDelivery(Base):
    __tablename__ = "report_deliveries"
    __table_args__ = (
        CheckConstraint("channel IN ('email','telegram')", name="ck_report_delivery_channel"),
        CheckConstraint(
            "status IN ('queued','sending','sent','failed','uncertain')",
            name="ck_report_delivery_status",
        ),
        CheckConstraint(
            "(channel = 'email' AND recipient_id IS NOT NULL AND integration_event_id IS NULL) OR "
            "(channel = 'telegram' AND recipient_id IS NULL AND email_message_id IS NULL)",
            name="ck_report_delivery_target",
        ),
        Index(
            "uq_report_delivery_email",
            "report_id",
            "recipient_id",
            unique=True,
            postgresql_where=text("channel = 'email'"),
        ),
        Index(
            "uq_report_delivery_telegram",
            "report_id",
            unique=True,
            postgresql_where=text("channel = 'telegram'"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    report_id: Mapped[UUID] = mapped_column(ForeignKey("report_drafts.id"), index=True)
    channel: Mapped[str] = mapped_column(String(10))
    recipient_id: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(String(12), server_default=text("'queued'"))
    email_message_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("email_messages.id"), unique=True
    )
    integration_event_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("integration_events.id"), unique=True
    )
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    telegram_message_id: Mapped[int | None] = mapped_column(BigInteger)
    last_error_code: Mapped[str | None] = mapped_column(String(64))
