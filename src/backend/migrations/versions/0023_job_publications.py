"""Add job_publications table and jobs:publish integration scope (T43)."""

import sqlalchemy as sa
from alembic import op

revision = "0023_job_publications"
down_revision = "0022_session_inbound_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "job_publications",
        sa.Column("id", sa.Uuid(), primary_key=True, nullable=False),
        sa.Column(
            "job_id",
            sa.Uuid(),
            sa.ForeignKey("jobs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("channel", sa.String(24), nullable=False),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            server_default=sa.text("'not_published'"),
        ),
        sa.Column(
            "action",
            sa.String(16),
            nullable=False,
            server_default=sa.text("'publish'"),
        ),
        sa.Column("revision", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("synced_revision", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("external_id", sa.String(200), nullable=True),
        sa.Column("external_url", sa.String(500), nullable=True),
        sa.Column("last_error_code", sa.String(64), nullable=True),
        sa.Column("requested_by", sa.Uuid(), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.UniqueConstraint("job_id", "channel", name="uq_job_publications_job_channel"),
        sa.CheckConstraint(
            "channel IN ('webhook', 'linkedin', 'facebook')",
            name="ck_job_publications_channel",
        ),
        sa.CheckConstraint(
            "status IN ('not_published', 'pending', 'published', 'unpublished', 'failed')",
            name="ck_job_publications_status",
        ),
        sa.CheckConstraint(
            "action IN ('publish', 'unpublish')",
            name="ck_job_publications_action",
        ),
        sa.CheckConstraint(
            "revision >= 0 AND synced_revision >= 0 AND synced_revision <= revision",
            name="ck_job_publications_revision",
        ),
    )
    op.create_index("ix_job_publications_job_id", "job_publications", ["job_id"])
    op.drop_constraint("ck_integration_token_scopes", "integration_tokens", type_="check")
    op.create_check_constraint(
        "ck_integration_token_scopes",
        "integration_tokens",
        "cardinality(scopes) BETWEEN 1 AND 6 AND "
        "scopes <@ ARRAY['tasks:create', 'reports:summary', 'cv:upload', "
        "'calendar:sync', 'reports:deliver', 'jobs:publish']::varchar[] "
        "AND array_position(scopes, NULL::varchar) IS NULL",
    )


def downgrade() -> None:
    # Existing jobs:publish tokens cannot satisfy the narrower check constraint;
    # refuse downgrade instead of silently changing authorization scope.
    op.drop_constraint("ck_integration_token_scopes", "integration_tokens", type_="check")
    op.create_check_constraint(
        "ck_integration_token_scopes",
        "integration_tokens",
        "cardinality(scopes) BETWEEN 1 AND 5 AND "
        "scopes <@ ARRAY['tasks:create', 'reports:summary', 'cv:upload', "
        "'calendar:sync', 'reports:deliver']::varchar[] "
        "AND array_position(scopes, NULL::varchar) IS NULL",
    )
    op.drop_index("ix_job_publications_job_id", table_name="job_publications")
    op.drop_table("job_publications")
