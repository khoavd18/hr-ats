"""Add metadata-only llm_usage_events table for T47 operations observability."""

import sqlalchemy as sa
from alembic import op

revision = "0019_llm_usage_events"
down_revision = "0018_sessions_password_reset"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "llm_usage_events",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("task", sa.String(length=40), nullable=False),
        sa.Column("provider", sa.String(length=40), nullable=False),
        sa.Column("model", sa.String(length=200), nullable=False),
        sa.Column("outcome", sa.String(length=40), nullable=False),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("duration_ms", sa.Float(), nullable=False),
        sa.Column(
            "job_id",
            sa.Uuid(),
            sa.ForeignKey("jobs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "task IN ('parse_cv', 'score_cv', 'report_narrative')",
            name="ck_llm_usage_events_task",
        ),
        sa.CheckConstraint(
            "input_tokens IS NULL OR input_tokens >= 0",
            name="ck_llm_usage_events_input_tokens",
        ),
        sa.CheckConstraint(
            "output_tokens IS NULL OR output_tokens >= 0",
            name="ck_llm_usage_events_output_tokens",
        ),
        sa.CheckConstraint("duration_ms >= 0", name="ck_llm_usage_events_duration_ms"),
    )
    op.create_index("ix_llm_usage_events_job_id", "llm_usage_events", ["job_id"])
    op.create_index("ix_llm_usage_events_created_at", "llm_usage_events", ["created_at"])
    op.create_index(
        "ix_llm_usage_events_created_task",
        "llm_usage_events",
        ["created_at", "task"],
    )


def downgrade() -> None:
    op.drop_index("ix_llm_usage_events_created_task", table_name="llm_usage_events")
    op.drop_index("ix_llm_usage_events_created_at", table_name="llm_usage_events")
    op.drop_index("ix_llm_usage_events_job_id", table_name="llm_usage_events")
    op.drop_table("llm_usage_events")
