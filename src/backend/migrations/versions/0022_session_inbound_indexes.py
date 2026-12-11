"""Add expires_at indexes for auth cleanup and inbound_emails.received_at index."""

from alembic import op

revision = "0022_session_inbound_indexes"
down_revision = "0021_inbound_channel"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("ix_user_sessions_expires_at", "user_sessions", ["expires_at"])
    op.create_index("ix_password_reset_tokens_expires_at", "password_reset_tokens", ["expires_at"])
    op.create_index("ix_inbound_emails_received_at", "inbound_emails", ["received_at"])


def downgrade() -> None:
    op.drop_index("ix_inbound_emails_received_at", table_name="inbound_emails")
    op.drop_index("ix_password_reset_tokens_expires_at", table_name="password_reset_tokens")
    op.drop_index("ix_user_sessions_expires_at", table_name="user_sessions")
