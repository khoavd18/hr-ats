"""T57: API tests for bulk email preview & human-confirmed send (isolation, RBAC, audit)."""

from __future__ import annotations

from datetime import date, timedelta
from unittest.mock import MagicMock

from sqlalchemy import select

from app.core.security import hash_password
from app.models import (
    Application,
    AuditLog,
    Candidate,
    EmailMessage,
    EmailTemplate,
    HiringUnit,
    Job,
    User,
)
from app.models.enums import ApplicationStage, EmailStatus, HiringUnitKind, JobStatus
from app.models.users import UserRole
from app.workers import email as email_worker
from tests.auth_helpers import PASSWORD, csrf_headers, sign_in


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


def test_bulk_email_preview_send_isolation_rbac_and_audit(client, db_session, account, monkeypatch):
    account.role = UserRole.admin
    outsider = _make_user(
        db_session, "t57-outsider@example.invalid", "HR Ngoài Job", UserRole.recruiter
    )
    unit = HiringUnit(name="Khối Công nghệ Giả", kind=HiringUnitKind.department)
    db_session.add(unit)
    db_session.flush()

    job_a = Job(
        hiring_unit_id=unit.id,
        title="Kỹ sư Backend Python",
        description="Mô tả giả",
        must_have=["Python"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=account.id,
    )
    job_b = Job(
        hiring_unit_id=unit.id,
        title="Chuyên viên QA",
        description="Mô tả giả",
        must_have=["QA"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=account.id,
    )
    db_session.add_all([job_a, job_b])
    db_session.flush()

    c1 = Candidate(
        full_name="Nguyễn An Giả",
        email="an@example.invalid",
        retention_until=date.today() + timedelta(days=365),
    )
    c2 = Candidate(
        full_name="Trần Bình Giả",
        email="binh@example.invalid",
        retention_until=date.today() + timedelta(days=365),
    )
    c_no_email = Candidate(
        full_name="Lê Không Email",
        email=None,
        retention_until=date.today() + timedelta(days=365),
    )
    c_other = Candidate(
        full_name="Phạm Job Khác",
        email="other@example.invalid",
        retention_until=date.today() + timedelta(days=365),
    )
    db_session.add_all([c1, c2, c_no_email, c_other])
    db_session.flush()

    app1 = Application(
        candidate_id=c1.id, job_id=job_a.id, owner_id=account.id, stage=ApplicationStage.rejected
    )
    app2 = Application(
        candidate_id=c2.id, job_id=job_a.id, owner_id=account.id, stage=ApplicationStage.rejected
    )
    app_no_email = Application(
        candidate_id=c_no_email.id,
        job_id=job_a.id,
        owner_id=account.id,
        stage=ApplicationStage.rejected,
    )
    app_other = Application(
        candidate_id=c_other.id,
        job_id=job_b.id,
        owner_id=account.id,
        stage=ApplicationStage.rejected,
    )
    db_session.add_all([app1, app2, app_no_email, app_other])
    db_session.flush()

    tpl = EmailTemplate(
        key="t57_bulk_reject",
        name="Thư cảm ơn T57",
        stage=ApplicationStage.rejected,
        subject="Cảm ơn {{candidate_name}} đã ứng tuyển {{job_title}}",
        body="Xin chào **{{candidate_name}}**, cảm ơn bạn đã quan tâm vị trí {{job_title}}.",
        is_active=True,
        requires_confirmation=True,
    )
    inactive_tpl = EmailTemplate(
        key="t57_inactive",
        name="Mẫu đã tắt",
        subject="Tắt",
        body="Tắt",
        is_active=False,
        requires_confirmation=True,
    )
    db_session.add_all([tpl, inactive_tpl])
    db_session.commit()

    publish_mock = MagicMock()
    monkeypatch.setattr(email_worker.send_email_message, "apply_async", publish_mock)

    sign_in(client)
    headers = csrf_headers(client)

    # 1. Preview renders ready items, skips missing email & cross-job IDOR without DB writes.
    preview_res = client.post(
        f"/api/v1/jobs/{job_a.id}/emails/bulk-preview",
        headers=headers,
        json={
            "application_ids": [
                str(app1.id),
                str(app2.id),
                str(app_no_email.id),
                str(app_other.id),
            ],
            "template_id": str(tpl.id),
        },
    )
    assert preview_res.status_code == 200
    assert preview_res.headers["cache-control"] == "no-store"
    assert preview_res.headers["x-content-type-options"] == "nosniff"
    p_data = preview_res.json()
    assert len(p_data["ready"]) == 2
    assert p_data["ready"][0]["to_email"] == "an@example.invalid"
    assert "Nguyễn An Giả" in p_data["ready"][0]["subject"]
    assert "<strong>Nguyễn An Giả</strong>" in p_data["ready"][0]["body_html"]
    skipped_by_app = {row["application_id"]: row for row in p_data["skipped"]}
    assert skipped_by_app[str(app_no_email.id)]["code"] == "EMAIL_NO_ADDRESS"
    assert skipped_by_app[str(app_other.id)]["code"] == "NOT_FOUND"
    assert skipped_by_app[str(app_other.id)]["candidate_name"] == ""
    assert db_session.scalars(select(EmailMessage)).all() == []
    publish_mock.assert_not_called()

    # Invalid Jinja syntax & inactive template are rejected with 422.
    bad_jinja = client.post(
        f"/api/v1/jobs/{job_a.id}/emails/bulk-preview",
        headers=headers,
        json={
            "application_ids": [str(app1.id)],
            "template_id": str(tpl.id),
            "body": "{% if 1 %}x{% endif %}",
        },
    )
    assert bad_jinja.status_code == 422

    bad_tpl = client.post(
        f"/api/v1/jobs/{job_a.id}/emails/bulk-preview",
        headers=headers,
        json={"application_ids": [str(app1.id)], "template_id": str(inactive_tpl.id)},
    )
    assert bad_tpl.status_code == 422

    # 2. bulk-send rejects missing or false `confirmed`.
    unconfirmed = client.post(
        f"/api/v1/jobs/{job_a.id}/emails/bulk-send",
        headers=headers,
        json={
            "application_ids": [str(app1.id)],
            "template_id": str(tpl.id),
            "confirmed": False,
        },
    )
    assert unconfirmed.status_code == 422
    publish_mock.assert_not_called()

    # 3. Confirmed bulk-send queues valid recipients, isolates errors, and records metadata audit.
    send_res = client.post(
        f"/api/v1/jobs/{job_a.id}/emails/bulk-send",
        headers=headers,
        json={
            "application_ids": [
                str(app1.id),
                str(app2.id),
                str(app_no_email.id),
                str(app_other.id),
            ],
            "template_id": str(tpl.id),
            "confirmed": True,
        },
    )
    assert send_res.status_code == 202
    s_data = send_res.json()
    assert len(s_data["queued"]) == 2
    assert {item["to_email"] for item in s_data["queued"]} == {
        "an@example.invalid",
        "binh@example.invalid",
    }
    assert len(s_data["failed"]) == 2
    assert publish_mock.call_count == 2

    audits = list(
        db_session.scalars(select(AuditLog).where(AuditLog.action == "email.bulk_confirmed"))
    )
    assert len(audits) == 1
    assert audits[0].details == {
        "template_id": str(tpl.id),
        "queued_count": 2,
        "failed_count": 2,
    }
    assert "an@example.invalid" not in repr(audits[0].details)

    # 4. Broker failure on 2nd item isolates to that item while keeping 1st queued.
    calls = {"n": 0}

    def fail_second(*_a, **_k):
        calls["n"] += 1
        if calls["n"] == 2:
            raise RuntimeError("broker down")

    monkeypatch.setattr(email_worker.send_email_message, "apply_async", fail_second)
    partial = client.post(
        f"/api/v1/jobs/{job_a.id}/emails/bulk-send",
        headers=headers,
        json={
            "application_ids": [str(app1.id), str(app2.id)],
            "template_id": str(tpl.id),
            "confirmed": True,
        },
    )
    assert partial.status_code == 202
    assert len(partial.json()["queued"]) == 1
    assert len(partial.json()["failed"]) == 1
    assert partial.json()["failed"][0]["code"] == "EMAIL_QUEUE_UNAVAILABLE"
    failed_rows = list(
        db_session.scalars(select(EmailMessage).where(EmailMessage.status == EmailStatus.failed))
    )
    assert len(failed_rows) == 1

    # 5. Outsider recruiter receives 403 on both endpoints.
    sign_in(client, email=outsider.email)
    out_headers = csrf_headers(client)
    assert (
        client.post(
            f"/api/v1/jobs/{job_a.id}/emails/bulk-preview",
            headers=out_headers,
            json={"application_ids": [str(app1.id)], "template_id": str(tpl.id)},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/jobs/{job_a.id}/emails/bulk-send",
            headers=out_headers,
            json={
                "application_ids": [str(app1.id)],
                "template_id": str(tpl.id),
                "confirmed": True,
            },
        ).status_code
        == 403
    )
