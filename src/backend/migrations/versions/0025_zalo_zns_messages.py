"""Add zalo_templates and zalo_messages tables for opt-in Zalo ZNS (T51)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0025_zalo_zns_messages"
down_revision = "0024_cv_form_consent"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "zalo_templates",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("template_id", sa.String(64), nullable=False),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("purpose", sa.String(32), nullable=False),
        sa.Column(
            "param_keys",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.UniqueConstraint("template_id", name="uq_zalo_templates_template_id"),
        sa.CheckConstraint(
            "purpose IN ('cv_received', 'interview_invite', 'interview_reminder', "
            "'offer_notice', 'rejection_notice')",
            name="ck_zalo_templates_purpose",
        ),
        sa.CheckConstraint(
            "jsonb_typeof(param_keys) = 'array'", name="ck_zalo_templates_param_keys"
        ),
    )
    op.create_table(
        "zalo_messages",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("application_id", sa.Uuid(), sa.ForeignKey("applications.id"), nullable=True),
        sa.Column("template_id", sa.Uuid(), sa.ForeignKey("zalo_templates.id"), nullable=True),
        sa.Column("to_phone", sa.String(20), nullable=True),
        sa.Column("template_data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default=sa.text("'draft'")),
        sa.Column("tracking_id", sa.String(64), nullable=True),
        sa.Column("external_message_id", sa.String(128), nullable=True),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("created_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("confirmed_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("tracking_id", name="uq_zalo_messages_tracking_id"),
        sa.CheckConstraint(
            "template_data IS NULL OR jsonb_typeof(template_data) = 'object'",
            name="ck_zalo_messages_template_data",
        ),
        sa.CheckConstraint(
            "status IN ('draft', 'queued', 'sending', 'sent', 'failed', 'cancelled')",
            name="ck_zalo_messages_status",
        ),
        sa.CheckConstraint(
            "status NOT IN ('queued', 'sending', 'sent') "
            "OR (confirmed_by IS NOT NULL AND confirmed_at IS NOT NULL)",
            name="ck_zalo_messages_confirmed",
        ),
    )
    op.create_index("ix_zalo_messages_application_id", "zalo_messages", ["application_id"])
    op.create_index("ix_zalo_messages_template_id", "zalo_messages", ["template_id"])
    op.create_index("ix_zalo_messages_created_by", "zalo_messages", ["created_by"])
    op.create_index(
        "ix_zalo_messages_rate_window",
        "zalo_messages",
        ["status", "sent_at", "updated_at"],
        postgresql_where=sa.text("status IN ('sent', 'sending')"),
    )


def downgrade() -> None:
    op.drop_index("ix_zalo_messages_rate_window", table_name="zalo_messages")
    op.drop_index("ix_zalo_messages_created_by", table_name="zalo_messages")
    op.drop_index("ix_zalo_messages_template_id", table_name="zalo_messages")
    op.drop_index("ix_zalo_messages_application_id", table_name="zalo_messages")
    op.drop_table("zalo_messages")
    op.drop_table("zalo_templates")
