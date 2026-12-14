"""T60: API tests for GET /api/v1/activities (filters, RBAC, eligibility, zero PII/note leak)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

from app.core.security import hash_password
from app.models import (
    Activity,
    Application,
    Candidate,
    HiringUnit,
    Job,
    User,
)
from app.models.enums import ActivityType, ApplicationStage, HiringUnitKind, JobStatus
from app.models.users import UserRole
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


def test_activities_feed_filters_rbac_eligibility_and_no_note_pii_leak(client, db_session, account):
    account.role = UserRole.admin
    rec_a = _make_user(db_session, "t60-reca@example.invalid", "HR An", UserRole.recruiter)
    rec_b = _make_user(db_session, "t60-recb@example.invalid", "HR Bình", UserRole.recruiter)

    unit = HiringUnit(name="Khối Công nghệ", kind=HiringUnitKind.department, is_active=True)
    db_session.add(unit)
    db_session.flush()

    job_a = Job(
        hiring_unit_id=unit.id,
        title="Backend Python",
        description="Mô tả giả",
        must_have=["Python"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=rec_a.id,
    )
    job_b = Job(
        hiring_unit_id=unit.id,
        title="Frontend Next.js",
        description="Mô tả giả",
        must_have=["React"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=rec_b.id,
    )
    db_session.add_all([job_a, job_b])
    db_session.flush()

    cand_ok = Candidate(
        full_name="Ứng viên Hoạt động",
        email="cand-t60@example.invalid",
        phone="0911222333",
        retention_until=date.today() + timedelta(days=365),
    )
    cand_expired = Candidate(
        full_name="Ứng viên Hết hạn",
        email="expired-t60@example.invalid",
        retention_until=date.today() - timedelta(days=1),
    )
    db_session.add_all([cand_ok, cand_expired])
    db_session.flush()

    app_a = Application(
        candidate_id=cand_ok.id,
        job_id=job_a.id,
        owner_id=rec_a.id,
        stage=ApplicationStage.submitted,
    )
    app_b = Application(
        candidate_id=cand_ok.id,
        job_id=job_b.id,
        owner_id=rec_b.id,
        stage=ApplicationStage.screening,
    )
    app_expired = Application(
        candidate_id=cand_expired.id,
        job_id=job_a.id,
        owner_id=rec_a.id,
        stage=ApplicationStage.new,
    )
    db_session.add_all([app_a, app_b, app_expired])
    db_session.flush()

    t1 = datetime(2026, 12, 10, 3, 0, tzinfo=UTC)
    t2 = datetime(2026, 12, 10, 4, 0, tzinfo=UTC)
    t3 = datetime(2026, 12, 10, 5, 0, tzinfo=UTC)

    db_session.add_all(
        [
            Activity(
                type=ActivityType.stage_changed,
                actor_id=rec_a.id,
                job_id=job_a.id,
                application_id=app_a.id,
                candidate_id=cand_ok.id,
                payload={"from_stage": "screening", "to_stage": "submitted"},
                occurred_at=t1,
            ),
            Activity(
                type=ActivityType.note,
                actor_id=rec_a.id,
                job_id=job_a.id,
                application_id=app_a.id,
                candidate_id=cand_ok.id,
                payload={"text": "Ghi chú bí mật không được lộ ra feed"},
                occurred_at=t2,
            ),
            Activity(
                type=ActivityType.ai_feedback,
                actor_id=rec_b.id,
                job_id=job_b.id,
                application_id=app_b.id,
                candidate_id=cand_ok.id,
                payload={"verdict": "disagree", "corrected_level": "high"},
                occurred_at=t3,
            ),
            # Should be excluded because linked candidate is expired.
            Activity(
                type=ActivityType.cv_uploaded,
                actor_id=rec_a.id,
                job_id=job_a.id,
                application_id=app_expired.id,
                candidate_id=cand_expired.id,
                payload={},
                occurred_at=t3,
            ),
            # Jobless standalone task_done by rec_b: invisible to rec_a.
            Activity(
                type=ActivityType.task_done,
                actor_id=rec_b.id,
                job_id=None,
                application_id=None,
                candidate_id=None,
                payload={},
                occurred_at=t2,
            ),
        ]
    )
    db_session.commit()

    sign_in(client)
    res = client.get("/api/v1/activities")
    assert res.status_code == 200
    assert res.headers["cache-control"] == "no-store"
    assert res.headers["x-content-type-options"] == "nosniff"
    for forbidden in (
        "cand-t60@example.invalid",
        "0911222333",
        "Ghi chú bí mật không được lộ ra feed",
        "Ứng viên Hết hạn",
    ):
        assert forbidden not in res.text

    body = res.json()
    assert body["total"] == 4
    assert body["type_counts"] == {
        "stage_changed": 1,
        "note": 1,
        "ai_feedback": 1,
        "task_done": 1,
    }
    assert body["items"][0]["type"] == "ai_feedback"
    assert body["items"][0]["meta"]["verdict"] == "disagree"
    assert body["items"][0]["meta"]["corrected_level"] == "high"

    # Type filter keeps full type_counts while narrowing items & total.
    by_type = client.get("/api/v1/activities?type=stage_changed")
    assert by_type.status_code == 200
    assert by_type.json()["total"] == 1
    assert by_type.json()["items"][0]["meta"]["from_stage"] == "screening"
    assert by_type.json()["items"][0]["meta"]["to_stage"] == "submitted"
    assert by_type.json()["type_counts"]["note"] == 1

    # Invalid date range rejected with 422.
    bad_range = client.get("/api/v1/activities?from=2026-12-10&to=2026-12-10")
    assert bad_range.status_code == 422

    # Recruiter RBAC: rec_a sees only job_a activities (2 items), never job_b or rec_b standalone.
    sign_in(client, email=rec_a.email)
    rec_res = client.get("/api/v1/activities")
    assert rec_res.status_code == 200
    assert rec_res.json()["total"] == 2
    assert "Frontend Next.js" not in rec_res.text

    # Explicit out-of-scope job_id or application_id returns 403 FORBIDDEN.
    assert client.get(f"/api/v1/activities?job_id={job_b.id}").status_code == 403
    assert client.get(f"/api/v1/activities?application_id={app_b.id}").status_code == 403
