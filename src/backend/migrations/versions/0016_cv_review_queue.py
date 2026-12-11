"""Retain review provenance without altering the original CV or intake source."""

import sqlalchemy as sa
from alembic import op

revision = "0016_cv_review_queue"
down_revision = "0015_google_calendar"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("cv_files", sa.Column("processing_code", sa.String(64)))
    op.add_column("cv_files", sa.Column("review_text", sa.Text()))
    op.add_column(
        "cv_files", sa.Column("review_candidate_id", sa.Uuid(), sa.ForeignKey("candidates.id"))
    )
    op.add_column("cv_files", sa.Column("reviewed_by", sa.Uuid(), sa.ForeignKey("users.id")))
    op.add_column("cv_files", sa.Column("reviewed_at", sa.DateTime(timezone=True)))
    op.add_column(
        "cv_files",
        sa.Column("review_revision", sa.Integer(), nullable=False, server_default=sa.text("0")),
    )
    op.create_check_constraint("ck_cv_files_review_revision", "cv_files", "review_revision >= 0")
    op.create_index("ix_cv_files_review_candidate_id", "cv_files", ["review_candidate_id"])
    op.create_index("ix_cv_files_review_queue", "cv_files", ["status", "created_at", "id"])


def downgrade() -> None:
    op.drop_index("ix_cv_files_review_queue", table_name="cv_files")
    op.drop_index("ix_cv_files_review_candidate_id", table_name="cv_files")
    op.drop_constraint("ck_cv_files_review_revision", "cv_files", type_="check")
    for name in (
        "review_revision",
        "reviewed_at",
        "reviewed_by",
        "review_candidate_id",
        "review_text",
        "processing_code",
    ):
        op.drop_column("cv_files", name)
