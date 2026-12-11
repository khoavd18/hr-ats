"""Approved Zalo ZNS templates and human-confirmed candidate ZNS messages (T51)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base
from app.models.mixins import RecordMixin, SoftDeleteMixin


class ZaloTemplate(RecordMixin, Base):
    __tablename__ = "zalo_templates"
    __table_args__ = (
        CheckConstraint(
            "purpose IN ('cv_received', 'interview_invite', 'interview_reminder', "
            "'offer_notice', 'rejection_notice')",
            name="ck_zalo_templates_purpose",
        ),
        CheckConstraint("jsonb_typeof(param_keys) = 'array'", name="ck_zalo_templates_param_keys"),
    )

    template_id: Mapped[str] = mapped_column(String(64), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    purpose: Mapped[str] = mapped_column(String(32))
    param_keys: Mapped[list[str]] = mapped_column(JSONB, server_default=text("'[]'::jsonb"))
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))


class ZaloMessage(RecordMixin, SoftDeleteMixin, Base):
    __tablename__ = "zalo_messages"
    __table_args__ = (
        CheckConstraint(
            "template_data IS NULL OR jsonb_typeof(template_data) = 'object'",
            name="ck_zalo_messages_template_data",
        ),
        CheckConstraint(
            "status IN ('draft', 'queued', 'sending', 'sent', 'failed', 'cancelled')",
            name="ck_zalo_messages_status",
        ),
        CheckConstraint(
            "status NOT IN ('queued', 'sending', 'sent') "
            "OR (confirmed_by IS NOT NULL AND confirmed_at IS NOT NULL)",
            name="ck_zalo_messages_confirmed",
        ),
        Index(
            "ix_zalo_messages_rate_window",
            "status",
            "sent_at",
            "updated_at",
            postgresql_where=text("status IN ('sent', 'sending')"),
        ),
    )

    application_id: Mapped[UUID | None] = mapped_column(ForeignKey("applications.id"), index=True)
    template_id: Mapped[UUID | None] = mapped_column(ForeignKey("zalo_templates.id"), index=True)
    to_phone: Mapped[str | None] = mapped_column(String(20))
    template_data: Mapped[dict[str, str] | None] = mapped_column(JSONB)
    status: Mapped[str] = mapped_column(String(16), server_default=text("'draft'"))
    tracking_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    external_message_id: Mapped[str | None] = mapped_column(String(128))
    error_code: Mapped[str | None] = mapped_column(String(64))
    created_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    confirmed_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
