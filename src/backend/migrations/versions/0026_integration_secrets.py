"""Add durable sealed integration_secrets table for rotating external tokens (T52)."""

import sqlalchemy as sa
from alembic import op

revision = "0026_integration_secrets"
down_revision = "0025_zalo_zns_messages"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "integration_secrets",
        sa.Column("key", sa.String(128), primary_key=True, nullable=False),
        sa.Column("sealed_value", sa.Text(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_table("integration_secrets")
