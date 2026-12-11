"""T48 tests: structured interview scorecards, rejection_reason_code, report, and purge."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import select, text

from app.core.security import hash_password
from app.models import AuditLog, Interview, InterviewScorecard, User
from app.models.enums import ApplicationStage
from app.models.users import UserRole
from app.services.privacy import freeze_candidate, purge_candidate
from app.storage import LocalStorage
from tests.api.test_pipeline import seed_records
from tests.auth_helpers import PASSWORD, csrf_headers, sign_in


def test_scorecard_upsert_average_audit_and_validation(client, account, db_session):
    records = seed_records(db_session, account)
    lead = User(
        email="lead-scorecard@example.invalid",
        full_name="Trưởng nhóm chấm điểm",
        role=UserRole.lead,
        password_hash=hash_password(PASSWORD),
    )
    db_session.add(lead)
    interview = Interview(
        application_id=records.application.id,
        round=1,
        scheduled_at=datetime.now(UTC) + timedelta(days=1),
        duration_minutes=60,
        interviewers=["Trưởng nhóm"],
    )
    db_session.add(interview)
    db_session.commit()

    sign_in(client)

    # Validation rejects empty criteria and out-of-range score
    bad = client.put(
        f"/api/v1/interviews/{interview.id}/scorecards/me",
        json={"recommendation": "yes", "overall_score": 6, "criteria_scores": []},
        headers=csrf_headers(client),
    )
    assert bad.status_code == 422

    # First reviewer creates scorecard (score 3) then updates to 4
    first = client.put(
        f"/api/v1/interviews/{interview.id}/scorecards/me",
        json={
            "recommendation": "neutral",
            "overall_score": 3,
            "criteria_scores": [{"criterion": "Chuyên môn", "score": 3, "note": "Khá"}],
            "strengths": "Cẩn thận",
            "concerns": "Ít kinh nghiệm thực tế",
        },
        headers=csrf_headers(client),
    )
    assert first.status_code == 200
    assert first.json()["is_mine"] is True

    updated = client.put(
        f"/api/v1/interviews/{interview.id}/scorecards/me",
        json={
            "recommendation": "yes",
            "overall_score": 4,
            "criteria_scores": [{"criterion": "Chuyên môn", "score": 4, "note": "Tốt"}],
            "strengths": "Tư duy hệ thống tốt",
            "concerns": None,
        },
        headers=csrf_headers(client),
    )
    assert updated.status_code == 200
    assert updated.json()["id"] == first.json()["id"]
    assert updated.json()["overall_score"] == 4

    # Audit log has metadata only for both saves (never free-text strengths)
    audit_details = list(
        db_session.scalars(
            select(AuditLog.details).where(
                AuditLog.action == "interview.scorecard_saved",
                AuditLog.entity_id == interview.id,
            )
        ).all()
    )
    assert {"recommendation": "neutral", "overall_score": 3, "criteria_count": 1} in audit_details
    assert {"recommendation": "yes", "overall_score": 4, "criteria_count": 1} in audit_details

    # Second reviewer adds score 5 -> average is 4.5
    client.cookies.clear()
    sign_in(client, lead.email)
    second = client.put(
        f"/api/v1/interviews/{interview.id}/scorecards/me",
        json={
            "recommendation": "strong_yes",
            "overall_score": 5,
            "criteria_scores": [{"criterion": "Giao tiếp", "score": 5}],
        },
        headers=csrf_headers(client),
    )
    assert second.status_code == 200

    listing = client.get(f"/api/v1/interviews/{interview.id}/scorecards")
    assert listing.status_code == 200
    payload = listing.json()
    assert payload["total"] == 2
    assert payload["average_score"] == pytest.approx(4.5)
    assert sum(1 for item in payload["items"] if item["is_mine"]) == 1

    # Outsider recruiter is denied 403
    client.cookies.clear()
    sign_in(client, records.other.email)
    assert client.get(f"/api/v1/interviews/{interview.id}/scorecards").status_code == 403


def test_rejection_code_persisted_reported_and_preserved_while_scorecard_pii_is_purged(
    client, account, db_session, tmp_path
):
    records = seed_records(db_session, account)
    interview = Interview(
        application_id=records.application.id,
        round=1,
        scheduled_at=datetime.now(UTC) - timedelta(days=1),
        duration_minutes=45,
        interviewers=["HR"],
    )
    db_session.add(interview)
    db_session.commit()

    sign_in(client)
    assert (
        client.put(
            f"/api/v1/interviews/{interview.id}/scorecards/me",
            json={
                "recommendation": "no",
                "overall_score": 2,
                "criteria_scores": [{"criterion": "SQL", "score": 2, "note": "Private sentinel"}],
                "strengths": "Private strength sentinel",
                "concerns": "Private concern sentinel",
            },
            headers=csrf_headers(client),
        ).status_code
        == 200
    )

    moved = client.post(
        f"/api/v1/applications/{records.application.id}/move",
        json={"to_stage": "rejected", "rejected_reason": "thiếu kỹ năng"},
        headers=csrf_headers(client),
    )
    assert moved.status_code == 200
    assert moved.json()["application"]["rejected_reason"] == "thiếu kỹ năng"
    assert moved.json()["application"]["rejected_reason_code"] == "missing_skills"

    today = datetime.now(UTC).date()
    start_day = (today - timedelta(days=2)).isoformat()
    end_day = (today + timedelta(days=2)).isoformat()
    params = f"from={start_day}&to={end_day}"
    report = client.get(f"/api/v1/reports/rejections?{params}")
    assert report.status_code == 200
    body = report.json()
    assert body["period"]["definition_status"] == "draft"
    assert body["total"] == 1
    assert body["unclassified"] == 0
    buckets = {item["code"]: item for item in body["items"]}
    assert buckets["missing_skills"] == {"code": "missing_skills", "count": 1, "share": 1.0}

    # Purge candidate: free-text scorecard fields become SQL NULL,
    # while categorical rejection_reason_code stays for aggregate stats.
    now = datetime.now(UTC)
    freeze_candidate(db_session, records.candidate.id, now)
    purge_candidate(
        db_session, LocalStorage(tmp_path), records.candidate.id, actor_id=account.id, now=now
    )

    raw_card = db_session.execute(
        text(
            "SELECT criteria_scores IS NULL, strengths IS NULL, concerns IS NULL, overall_score "
            "FROM interview_scorecards WHERE interview_id = :iid"
        ),
        {"iid": interview.id},
    ).one()
    assert raw_card == (True, True, True, 2)

    after_report = client.get(f"/api/v1/reports/rejections?{params}")
    assert after_report.status_code == 200
    assert after_report.json()["total"] == 1
    assert db_session.scalar(select(InterviewScorecard.strengths).limit(1)) is None


def test_rejection_undo_clears_code_and_respects_vietnam_midnight_and_unclassified(
    client, db_session, account
) -> None:
    records = seed_records(db_session, account)
    db_session.commit()
    sign_in(client)

    moved = client.post(
        f"/api/v1/applications/{records.application.id}/move",
        json={"to_stage": "rejected", "rejected_reason": "thiếu kinh nghiệm"},
        headers=csrf_headers(client),
    )
    assert moved.status_code == 200
    assert moved.json()["application"]["rejected_reason_code"] == "missing_experience"

    undone = client.post(
        f"/api/v1/applications/{records.application.id}/undo",
        headers=csrf_headers(client),
    )
    assert undone.status_code == 200
    db_session.refresh(records.application)
    assert records.application.rejected_reason is None
    assert records.application.rejected_reason_code is None

    # 2026-12-10 17:00:00 UTC == 2026-12-11 00:00:00 Asia/Ho_Chi_Minh (belongs to 2026-12-11).
    records.application.stage = ApplicationStage.rejected
    records.application.rejected_reason_code = None
    records.application.stage_entered_at = datetime(2026, 12, 10, 17, 0, tzinfo=UTC)
    db_session.commit()

    prev_day = client.get("/api/v1/reports/rejections?from=2026-12-10&to=2026-12-11")
    assert prev_day.status_code == 200
    assert prev_day.json()["total"] == 0

    next_day = client.get("/api/v1/reports/rejections?from=2026-12-11&to=2026-12-12")
    assert next_day.status_code == 200
    assert next_day.json()["total"] == 1
    assert next_day.json()["unclassified"] == 1
