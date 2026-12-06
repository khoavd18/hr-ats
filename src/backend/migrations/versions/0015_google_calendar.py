"""Add Google Calendar revisions and the narrowly scoped integration capability."""

import sqlalchemy as sa
from alembic import op

revision = "0015_google_calendar"
down_revision = "0014_integration_event_expiry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "interviews",
        sa.Column("calendar_revision", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.add_column(
        "interviews",
        sa.Column(
            "calendar_synced_revision", sa.Integer(), nullable=False, server_default=sa.text("0")
        ),
    )
    op.add_column("interviews", sa.Column("calendar_meeting_url", sa.String(200)))
    op.create_check_constraint(
        "ck_interviews_calendar_revision",
        "interviews",
        "calendar_revision >= 0 AND calendar_synced_revision >= 0 "
        "AND calendar_synced_revision <= calendar_revision",
    )
    op.drop_constraint("ck_integration_token_scopes", "integration_tokens", type_="check")
    op.create_check_constraint(
        "ck_integration_token_scopes",
        "integration_tokens",
        "cardinality(scopes) BETWEEN 1 AND 4 AND "
        "scopes <@ ARRAY['tasks:create', 'reports:summary', 'cv:upload', 'calendar:sync']"
        "::varchar[] "
        "AND array_position(scopes, NULL::varchar) IS NULL",
    )


def downgrade() -> None:
    # Existing calendar tokens cannot satisfy the old capability constraint.
    # Refuse instead of silently dropping or widening their authorization.
    op.drop_constraint("ck_integration_token_scopes", "integration_tokens", type_="check")
    op.create_check_constraint(
        "ck_integration_token_scopes",
        "integration_tokens",
        "cardinality(scopes) BETWEEN 1 AND 3 AND "
        "scopes <@ ARRAY['tasks:create', 'reports:summary', 'cv:upload']::varchar[] "
        "AND array_position(scopes, NULL::varchar) IS NULL",
    )
    op.drop_constraint("ck_interviews_calendar_revision", "interviews", type_="check")
    op.drop_column("interviews", "calendar_meeting_url")
    op.drop_column("interviews", "calendar_synced_revision")
    op.drop_column("interviews", "calendar_revision")
