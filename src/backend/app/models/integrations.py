from datetime import date, datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

WEBHOOK_PATH_PATTERN = r"^/webhook/hr-ats/[a-z0-9-]+(/[a-z0-9-]+)*$"


class IntegrationToken(Base):
    __tablename__ = "integration_tokens"
    __table_args__ = (
        CheckConstraint(
            "cardinality(scopes) BETWEEN 1 AND 6 AND "
            "scopes <@ ARRAY['tasks:create', 'reports:summary', 'cv:upload', "
            "'calendar:sync', 'reports:deliver', 'jobs:publish']"
            "::varchar[] "
            "AND array_position(scopes, NULL::varchar) IS NULL",
            name="ck_integration_token_scopes",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    sponsor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    token_hash: Mapped[str] = mapped_column(String(64))
    scopes: Mapped[list[str]] = mapped_column(ARRAY(String))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class WebhookEndpoint(Base):
    __tablename__ = "webhook_endpoints"
    __table_args__ = (
        UniqueConstraint("path", name="uq_webhook_endpoint_path"),
        CheckConstraint(f"path ~ '{WEBHOOK_PATH_PATTERN}'", name="ck_webhook_endpoint_path"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    path: Mapped[str] = mapped_column(String(200))
    enabled: Mapped[bool] = mapped_column(Boolean, server_default=text("false"))


class IntegrationEvent(Base):
    __tablename__ = "integration_events"
    __table_args__ = (
        UniqueConstraint(
            "endpoint_id", "event_type", "dedupe_key", name="uq_integration_event_delivery"
        ),
        CheckConstraint("attempts BETWEEN 0 AND 4", name="ck_integration_event_attempts"),
        CheckConstraint(
            "delivered_at IS NULL OR failed_at IS NULL", name="ck_integration_event_outcome"
        ),
        CheckConstraint("jsonb_typeof(payload) = 'object'", name="ck_integration_event_payload"),
        Index(
            "ix_integration_event_pending",
            "next_attempt_at",
            "id",
            postgresql_where=text("delivered_at IS NULL AND failed_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    endpoint_id: Mapped[UUID] = mapped_column(ForeignKey("webhook_endpoints.id"))
    event_type: Mapped[str] = mapped_column(String(64))
    dedupe_key: Mapped[UUID]
    payload: Mapped[dict[str, int | str]] = mapped_column(JSONB)
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class OverdueWebhookEvent(Base):
    __tablename__ = "overdue_webhook_events"
    __table_args__ = (
        UniqueConstraint("user_id", "reminder_day", name="uq_overdue_webhook_user_day"),
        CheckConstraint("overdue_count > 0", name="ck_overdue_webhook_positive_count"),
        CheckConstraint("attempts >= 0", name="ck_overdue_webhook_attempts"),
        Index(
            "ix_overdue_webhook_pending",
            "user_id",
            "next_attempt_at",
            postgresql_where=text("delivered_at IS NULL"),
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    reminder_day: Mapped[date]
    overdue_count: Mapped[int]
    attempts: Mapped[int] = mapped_column(server_default=text("0"))
    next_attempt_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class JobPublication(Base):
    __tablename__ = "job_publications"
    __table_args__ = (
        UniqueConstraint("job_id", "channel", name="uq_job_publications_job_channel"),
        CheckConstraint(
            "channel IN ('webhook', 'linkedin', 'facebook')",
            name="ck_job_publications_channel",
        ),
        CheckConstraint(
            "status IN ('not_published', 'pending', 'published', 'unpublished', 'failed')",
            name="ck_job_publications_status",
        ),
        CheckConstraint(
            "action IN ('publish', 'unpublish')",
            name="ck_job_publications_action",
        ),
        CheckConstraint(
            "revision >= 0 AND synced_revision >= 0 AND synced_revision <= revision",
            name="ck_job_publications_revision",
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    job_id: Mapped[UUID] = mapped_column(ForeignKey("jobs.id", ondelete="CASCADE"), index=True)
    channel: Mapped[str] = mapped_column(String(24))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'not_published'"))
    action: Mapped[str] = mapped_column(String(16), server_default=text("'publish'"))
    revision: Mapped[int] = mapped_column(server_default=text("0"))
    synced_revision: Mapped[int] = mapped_column(server_default=text("0"))
    external_id: Mapped[str | None] = mapped_column(String(200))
    external_url: Mapped[str | None] = mapped_column(String(500))
    last_error_code: Mapped[str | None] = mapped_column(String(64))
    requested_by: Mapped[UUID | None] = mapped_column(ForeignKey("users.id"))
    requested_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )


class IntegrationSecret(Base):
    """Durable Encrypt-then-MAC store for rotating external integration tokens (e.g. Zalo OA)."""

    __tablename__ = "integration_secrets"

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    sealed_value: Mapped[str] = mapped_column(Text)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()")
    )
