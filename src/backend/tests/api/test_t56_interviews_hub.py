"""T56: API tests for enriched GET /api/v1/interviews hub (filters, scorecards, conflicts, RBAC)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from app.core.security import hash_password
from app.models.applications import Application
from app.models.candidates import Candidate
from app.models.enums import ApplicationStage, HiringUnitKind, JobStatus
from app.models.jobs import HiringUnit, Job
from app.models.recruitment import Interview, InterviewScorecard
from app.models.users import User, UserRole
from tests.auth_helpers import PASSWORD, sign_in


def _make_user(db_session, email: str, name: str, role: UserRole) -> User:
    user = User(
        email=email,
        full_name=name,
        role=role,
        password_hash=hash_password(PASSWORD),
    )
    db_session.add(user)
    db_session.flush()
    return user


def test_interviews_hub_context_filters_conflicts_scorecards_and_rbac(client, db_session, account):
    account.role = UserRole.admin
    account.full_name = "Quản trị Giả"
    recruiter = _make_user(
        db_session, "t56-rec@example.invalid", "HR Tuyển Dụng", UserRole.recruiter
    )
    other = _make_user(db_session, "t56-other@example.invalid", "HR Khác", UserRole.recruiter)

    unit = HiringUnit(name="Khối Sản Phẩm Giả", kind=HiringUnitKind.department)
    db_session.add(unit)
    db_session.flush()

    job_a = Job(
        hiring_unit_id=unit.id,
        title="Kỹ sư Backend 100% Python",
        description="Mô tả giả",
        must_have=["Python"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=recruiter.id,
    )
    job_b = Job(
        hiring_unit_id=unit.id,
        title="Chuyên viên Thiết kế UI",
        description="Mô tả giả",
        must_have=["Figma"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=other.id,
    )
    db_session.add_all([job_a, job_b])
    db_session.flush()

    cand_1 = Candidate(
        full_name="Nguyễn Minh Giả",
        email="secret-cand1@example.invalid",
        phone="0912345678",
        retention_until=date.today() + timedelta(days=365),
    )
    cand_2 = Candidate(
        full_name="Trần Hoàng Mẫu",
        email="secret-cand2@example.invalid",
        phone="0987654321",
        retention_until=date.today() + timedelta(days=365),
    )
    db_session.add_all([cand_1, cand_2])
    db_session.flush()

    app_1 = Application(
        candidate_id=cand_1.id,
        job_id=job_a.id,
        owner_id=recruiter.id,
        stage=ApplicationStage.interview,
    )
    app_2 = Application(
        candidate_id=cand_2.id,
        job_id=job_b.id,
        owner_id=other.id,
        stage=ApplicationStage.interview,
    )
    db_session.add_all([app_1, app_2])
    db_session.flush()

    # Two overlapping pending interviews: different jobs/owners, same interviewer.
    int_1 = Interview(
        application_id=app_1.id,
        round=1,
        scheduled_at=datetime(2026, 12, 15, 2, 0, tzinfo=UTC),  # 09:00 +07:00
        duration_minutes=60,
        location_or_link="Phòng họp A1",
        interviewers=["Trưởng nhóm An"],
        result="pending",
        calendar_meeting_url="https://meet.google.com/abc-defg-hij",
    )
    int_2 = Interview(
        application_id=app_2.id,
        round=1,
        scheduled_at=datetime(2026, 12, 15, 2, 30, tzinfo=UTC),  # 09:30 +07:00 (overlaps int_1)
        duration_minutes=60,
        location_or_link="https://meet.example.invalid/room",
        interviewers=["trưởng nhóm   an"],
        result="pending",
    )
    # Non-conflicting completed interview on same owner later that morning.
    int_3 = Interview(
        application_id=app_1.id,
        round=2,
        scheduled_at=datetime(2026, 12, 15, 3, 0, tzinfo=UTC),  # 10:00 +07:00 (adjacent to int_1)
        duration_minutes=60,
        interviewers=["Trưởng nhóm An"],
        result="pass",
    )
    db_session.add_all([int_1, int_2, int_3])
    db_session.flush()

    # Add 1 active scorecard + 1 soft-deleted scorecard on int_1.
    db_session.add(
        InterviewScorecard(
            interview_id=int_1.id,
            reviewer_id=account.id,
            recommendation="yes",
            overall_score=4,
            criteria_scores=[],
        )
    )
    db_session.add(
        InterviewScorecard(
            interview_id=int_1.id,
            reviewer_id=recruiter.id,
            recommendation="neutral",
            overall_score=3,
            criteria_scores=[],
            deleted_at=datetime.now(UTC),
        )
    )
    db_session.commit()

    # Admin sees all 3 interviews with enriched context, conflict flags, and zero candidate PII.
    sign_in(client)
    res_all = client.get("/api/v1/interviews?mine=false")
    assert res_all.status_code == 200
    assert res_all.headers["cache-control"] == "no-store"
    body = res_all.json()
    assert body["total"] == 3
    assert body["conflict_count"] == 2
    assert "secret-cand1@example.invalid" not in res_all.text
    assert "0912345678" not in res_all.text

    by_id = {item["id"]: item for item in body["items"]}
    first = by_id[str(int_1.id)]
    assert first["candidate_name"] == "Nguyễn Minh Giả"
    assert first["job_id"] == str(job_a.id)
    assert first["job_title"] == "Kỹ sư Backend 100% Python"
    assert first["owner_name"] == "HR Tuyển Dụng"
    assert first["scorecard_count"] == 1
    assert first["calendar_meeting_url"] == "https://meet.google.com/abc-defg-hij"
    assert first["has_conflict"] is True
    assert by_id[str(int_2.id)]["has_conflict"] is True
    assert by_id[str(int_3.id)]["has_conflict"] is False

    # Filter by result=pass, job_id, and literal `%` search.
    res_pass = client.get("/api/v1/interviews?mine=false&result=pass")
    assert res_pass.status_code == 200
    assert res_pass.json()["total"] == 1
    assert res_pass.json()["items"][0]["id"] == str(int_3.id)

    res_job = client.get(f"/api/v1/interviews?mine=false&job_id={job_b.id}")
    assert res_job.status_code == 200
    assert res_job.json()["total"] == 1
    assert res_job.json()["items"][0]["id"] == str(int_2.id)

    # Literal `%` matches "100%" in job_a title only, not arbitrary wildcards in job_b.
    res_q = client.get("/api/v1/interviews?mine=false&q=100%25")
    assert res_q.status_code == 200
    assert res_q.json()["total"] == 2
    assert {item["job_id"] for item in res_q.json()["items"]} == {str(job_a.id)}

    # Recruiter scope: sees only job_a interviews, cannot read job_b even when passing job_b.id.
    sign_in(client, email="t56-rec@example.invalid")
    rec_all = client.get("/api/v1/interviews?mine=false")
    assert rec_all.status_code == 200
    assert rec_all.json()["total"] == 2
    assert {item["job_id"] for item in rec_all.json()["items"]} == {str(job_a.id)}
    # job_b is outside recruiter's RBAC scope, so int_2 is invisible and does not leak conflicts.
    assert rec_all.json()["conflict_count"] == 0

    rec_other_job = client.get(f"/api/v1/interviews?mine=false&job_id={job_b.id}")
    assert rec_other_job.status_code == 200
    assert rec_other_job.json()["total"] == 0
