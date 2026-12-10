"""Persist count-only AI report drafts and human-approved deliveries."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0017_report_approvals"
down_revision = "0016_cv_review_queue"
branch_labels = None
depends_on = None

KEYS = ("new_cvs", "screened", "submitted", "interviews", "offers", "placements", "overdue_jobs")
SNAPSHOT_CHECK = (
    "jsonb_typeof(snapshot) = 'object' AND "
    "snapshot ?& ARRAY['new_cvs','screened','submitted','interviews',"
    "'offers','placements','overdue_jobs'] AND "
    "(snapshot - ARRAY['new_cvs','screened','submitted','interviews',"
    "'offers','placements','overdue_jobs']) = '{}'::jsonb AND "
    + " AND ".join(
        f"(jsonb_typeof(snapshot->'{key}') = 'number' AND (snapshot->>'{key}') ~ '^[0-9]+$')"
        for key in KEYS
    )
)


def _scopes(new: bool) -> None:
    op.drop_constraint("ck_integration_token_scopes", "integration_tokens", type_="check")
    maximum = 5 if new else 4
    allowed = "'tasks:create', 'reports:summary', 'cv:upload', 'calendar:sync'"
    if new:
        allowed += ", 'reports:deliver'"
    op.create_check_constraint(
        "ck_integration_token_scopes",
        "integration_tokens",
        f"cardinality(scopes) BETWEEN 1 AND {maximum} AND scopes <@ ARRAY[{allowed}]::varchar[] "
        "AND array_position(scopes, NULL::varchar) IS NULL",
    )


def upgrade() -> None:
    _scopes(True)
    op.create_table(
        "report_drafts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column("kind", sa.String(10), nullable=False),
        sa.Column("from_date", sa.Date(), nullable=False),
        sa.Column("to_date", sa.Date(), nullable=False),
        sa.Column("as_of", sa.DateTime(timezone=True), nullable=False),
        sa.Column("snapshot", postgresql.JSONB(), nullable=False),
        sa.Column(
            "definition_status", sa.String(10), nullable=False, server_default=sa.text("'draft'")
        ),
        sa.Column("status", sa.String(12), nullable=False, server_default=sa.text("'pending'")),
        sa.Column("revision", sa.Integer(), nullable=False, server_default=sa.text("1")),
        sa.Column("text", sa.Text()),
        sa.Column("ai_text", sa.Text()),
        sa.Column("ai_model", sa.String(200)),
        sa.Column("ai_prompt_version", sa.String(100)),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("approved_by", sa.Uuid(), sa.ForeignKey("users.id", ondelete="SET NULL")),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("approved_revision", sa.Integer()),
        sa.UniqueConstraint("kind", "from_date", "to_date", name="uq_report_draft_period"),
        sa.CheckConstraint("kind IN ('daily','weekly')", name="ck_report_draft_kind"),
        sa.CheckConstraint("to_date > from_date", name="ck_report_draft_period"),
        sa.CheckConstraint("definition_status = 'draft'", name="ck_report_draft_definition"),
        sa.CheckConstraint(
            "status IN ('pending','generating','ready','failed','approved')",
            name="ck_report_draft_status",
        ),
        sa.CheckConstraint("revision >= 1", name="ck_report_draft_revision"),
        sa.CheckConstraint(SNAPSHOT_CHECK, name="ck_report_draft_snapshot"),
        sa.CheckConstraint(
            "(status = 'approved' AND approved_at IS NOT NULL "
            "AND approved_revision = revision AND text IS NOT NULL) OR "
            "(status <> 'approved' AND approved_at IS NULL "
            "AND approved_revision IS NULL AND approved_by IS NULL)",
            name="ck_report_draft_approval",
        ),
    )
    op.create_index("ix_report_draft_created", "report_drafts", ["created_at", "id"])
    op.create_table(
        "report_deliveries",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("report_id", sa.Uuid(), sa.ForeignKey("report_drafts.id"), nullable=False),
        sa.Column("channel", sa.String(10), nullable=False),
        sa.Column("recipient_id", sa.Uuid(), sa.ForeignKey("users.id")),
        sa.Column("status", sa.String(12), nullable=False, server_default=sa.text("'queued'")),
        sa.Column("email_message_id", sa.Uuid(), sa.ForeignKey("email_messages.id"), unique=True),
        sa.Column(
            "integration_event_id", sa.Uuid(), sa.ForeignKey("integration_events.id"), unique=True
        ),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
        sa.Column("telegram_message_id", sa.BigInteger()),
        sa.Column("last_error_code", sa.String(64)),
        sa.CheckConstraint("channel IN ('email','telegram')", name="ck_report_delivery_channel"),
        sa.CheckConstraint(
            "status IN ('queued','sending','sent','failed','uncertain')",
            name="ck_report_delivery_status",
        ),
        sa.CheckConstraint(
            "(channel = 'email' AND recipient_id IS NOT NULL AND integration_event_id IS NULL) OR "
            "(channel = 'telegram' AND recipient_id IS NULL AND email_message_id IS NULL)",
            name="ck_report_delivery_target",
        ),
    )
    op.create_index("ix_report_deliveries_report_id", "report_deliveries", ["report_id"])
    op.create_index(
        "uq_report_delivery_email",
        "report_deliveries",
        ["report_id", "recipient_id"],
        unique=True,
        postgresql_where=sa.text("channel = 'email'"),
    )
    op.create_index(
        "uq_report_delivery_telegram",
        "report_deliveries",
        ["report_id"],
        unique=True,
        postgresql_where=sa.text("channel = 'telegram'"),
    )


def downgrade() -> None:
    op.drop_table("report_deliveries")
    op.drop_table("report_drafts")
    # Refuse downgrade if active data depends on the new scope, rather than
    # silently deleting a credential or widening its authorization.
    _scopes(False)
