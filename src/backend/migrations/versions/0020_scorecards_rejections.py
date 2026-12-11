"""Add interview_scorecards table and applications.rejected_reason_code for T48."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0020_scorecards_rejections"
down_revision = "0019_llm_usage_events"
branch_labels = None
depends_on = None

REASON_MAP = (
    ("thiếu kỹ năng", "missing_skills"),
    ("thiếu kinh nghiệm", "missing_experience"),
    ("lương không phù hợp", "salary_mismatch"),
    ("ứng viên không phản hồi", "no_response"),
    ("đơn vị tuyển từ chối", "hiring_unit_declined"),
    ("khác", "other"),
)


def upgrade() -> None:
    op.add_column(
        "applications",
        sa.Column("rejected_reason_code", sa.String(length=32), nullable=True),
    )
    op.create_check_constraint(
        "ck_applications_rejected_reason_code",
        "applications",
        "rejected_reason_code IS NULL OR rejected_reason_code IN ("
        "'missing_skills', 'missing_experience', 'salary_mismatch', "
        "'no_response', 'hiring_unit_declined', 'other')",
    )
    op.create_index(
        "ix_applications_rejected_reason_code",
        "applications",
        ["rejected_reason_code"],
    )
    for label, code in REASON_MAP:
        op.execute(
            sa.text(
                "UPDATE applications SET rejected_reason_code = :code "
                "WHERE rejected_reason = :label AND rejected_reason_code IS NULL"
            ).bindparams(code=code, label=label)
        )

    op.create_table(
        "interview_scorecards",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "interview_id",
            sa.Uuid(),
            sa.ForeignKey("interviews.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "reviewer_id",
            sa.Uuid(),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column("recommendation", sa.String(length=16), nullable=False),
        sa.Column("overall_score", sa.Integer(), nullable=False),
        sa.Column(
            "criteria_scores",
            postgresql.JSONB(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=True,
        ),
        sa.Column("strengths", sa.Text(), nullable=True),
        sa.Column("concerns", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("interview_id", "reviewer_id", name="uq_scorecard_interview_reviewer"),
        sa.CheckConstraint(
            "recommendation IN ('strong_yes', 'yes', 'neutral', 'no', 'strong_no')",
            name="ck_interview_scorecards_recommendation",
        ),
        sa.CheckConstraint(
            "overall_score BETWEEN 1 AND 5",
            name="ck_interview_scorecards_overall_score",
        ),
        sa.CheckConstraint(
            "criteria_scores IS NULL OR jsonb_typeof(criteria_scores) = 'array'",
            name="ck_interview_scorecards_criteria",
        ),
    )
    op.create_index(
        "ix_interview_scorecards_interview_id", "interview_scorecards", ["interview_id"]
    )
    op.create_index("ix_interview_scorecards_reviewer_id", "interview_scorecards", ["reviewer_id"])


def downgrade() -> None:
    op.drop_index("ix_interview_scorecards_reviewer_id", table_name="interview_scorecards")
    op.drop_index("ix_interview_scorecards_interview_id", table_name="interview_scorecards")
    op.drop_table("interview_scorecards")
    op.drop_index("ix_applications_rejected_reason_code", table_name="applications")
    op.drop_constraint("ck_applications_rejected_reason_code", "applications", type_="check")
    op.drop_column("applications", "rejected_reason_code")
