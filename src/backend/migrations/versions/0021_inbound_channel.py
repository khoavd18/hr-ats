"""Add inbound_emails.channel column for T49 VN recruiting source tracking."""

import sqlalchemy as sa
from alembic import op

revision = "0021_inbound_channel"
down_revision = "0020_scorecards_rejections"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "inbound_emails",
        sa.Column(
            "channel",
            sa.String(length=24),
            server_default=sa.text("'direct_email'"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_inbound_emails_channel",
        "inbound_emails",
        "channel IN ('topcv', 'vietnamworks', 'linkedin', 'itviec', "
        "'careerviet', 'glints', 'direct_email')",
    )
    op.create_index("ix_inbound_emails_channel", "inbound_emails", ["channel"])


def downgrade() -> None:
    op.drop_index("ix_inbound_emails_channel", table_name="inbound_emails")
    op.drop_constraint("ck_inbound_emails_channel", "inbound_emails", type_="check")
    op.drop_column("inbound_emails", "channel")
