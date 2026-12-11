"""Add opt-in CV form intake consent and idempotency columns on cv_files (T42)."""

import sqlalchemy as sa
from alembic import op

revision = "0024_cv_form_consent"
down_revision = "0023_job_publications"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "cv_files", sa.Column("intake_consent_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.add_column("cv_files", sa.Column("intake_consent_version", sa.String(64), nullable=True))
    op.add_column("cv_files", sa.Column("intake_consent_note", sa.String(500), nullable=True))
    op.add_column("cv_files", sa.Column("intake_source_form", sa.String(64), nullable=True))
    op.add_column("cv_files", sa.Column("intake_idempotency_hash", sa.String(64), nullable=True))
    op.create_index(
        "uq_cv_files_intake_idempotency_hash",
        "cv_files",
        ["intake_idempotency_hash"],
        unique=True,
        postgresql_where=sa.text("intake_idempotency_hash IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_cv_files_intake_idempotency_hash", table_name="cv_files")
    op.drop_column("cv_files", "intake_idempotency_hash")
    op.drop_column("cv_files", "intake_source_form")
    op.drop_column("cv_files", "intake_consent_note")
    op.drop_column("cv_files", "intake_consent_version")
    op.drop_column("cv_files", "intake_consent_at")
