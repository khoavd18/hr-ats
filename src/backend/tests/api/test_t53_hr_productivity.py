"""T53: Clone Job, bulk stage move/undo, Job candidate source filter, and report Excel exports."""

from datetime import UTC, date, datetime
from io import BytesIO
from uuid import UUID, uuid4

from openpyxl import load_workbook
from sqlalchemy import func, select

from app.core.security import hash_password
from app.models import (
    Application,
    AuditLog,
    Candidate,
    EmailMessage,
    HiringUnit,
    InboundEmail,
    Job,
    JobMember,
    User,
)
from app.models.enums import (
    ApplicationStage,
    CandidateSource,
    HiringUnitKind,
    JobStatus,
    ProcessingStatus,
)
from app.models.users import UserRole
from tests.auth_helpers import csrf_headers, sign_in


def _seed_t53(db_session, account):
    unit = HiringUnit(name="Khối Sản phẩm giả T53", kind=HiringUnitKind.department)
    active_member = User(
        email="member-active-t53@example.invalid",
        full_name="Thành viên đang hoạt động",
        role=UserRole.recruiter,
        password_hash=hash_password("synthetic-t53-password"),
    )
    inactive_member = User(
        email="member-inactive-t53@example.invalid",
        full_name="Thành viên đã khoá",
        role=UserRole.recruiter,
        is_active=False,
        password_hash=hash_password("synthetic-t53-password"),
    )
    outsider = User(
        email="outsider-t53@example.invalid",
        full_name="Người ngoài Job giả",
        role=UserRole.recruiter,
        password_hash=hash_password("synthetic-t53-password"),
    )
    db_session.add_all([unit, active_member, inactive_member, outsider])
    db_session.flush()

    job = Job(
        title="Kỹ sư Dữ liệu giả T53",
        hiring_unit_id=unit.id,
        owner_id=account.id,
        status=JobStatus.open,
        description="Mô tả công việc tổng hợp cho kiểm thử T53.",
        must_have=["Python", "SQL"],
        nice_to_have=["dbt"],
        location="TP.HCM",
        employment_type="Toàn thời gian",
        salary_min=25_000_000,
        salary_max=40_000_000,
        headcount=2,
        deadline=date(2026, 12, 31),
        opened_at=datetime.now(UTC),
    )
    other_job = Job(
        title="Vị trí khác giả T53",
        hiring_unit_id=unit.id,
        owner_id=outsider.id,
        status=JobStatus.open,
        description="Mô tả khác.",
        must_have=["Go"],
    )
    db_session.add_all([job, other_job])
    db_session.flush()
    db_session.add_all(
        [
            JobMember(job_id=job.id, user_id=active_member.id),
            JobMember(job_id=job.id, user_id=inactive_member.id),
        ]
    )

    c_upload = Candidate(
        full_name="Ứng viên Upload Giả",
        email="upload-t53@example.invalid",
        source=CandidateSource.upload,
        retention_until=date(2099, 1, 1),
    )
    c_email = Candidate(
        full_name="Ứng viên Email Giả",
        email="email-t53@example.invalid",
        source=CandidateSource.email,
        retention_until=date(2099, 1, 1),
    )
    c_form = Candidate(
        full_name="Ứng viên Form Giả",
        email="form-t53@example.invalid",
        source=CandidateSource.form,
        retention_until=date(2099, 1, 1),
    )
    db_session.add_all([c_upload, c_email, c_form])
    db_session.flush()

    app1 = Application(
        job_id=job.id,
        candidate_id=c_upload.id,
        owner_id=account.id,
        stage=ApplicationStage.new,
        ai_status=ProcessingStatus.done,
    )
    app2 = Application(
        job_id=job.id,
        candidate_id=c_email.id,
        owner_id=account.id,
        stage=ApplicationStage.new,
        ai_status=ProcessingStatus.done,
    )
    app3 = Application(
        job_id=job.id,
        candidate_id=c_form.id,
        owner_id=account.id,
        stage=ApplicationStage.hired,
        ai_status=ProcessingStatus.done,
    )
    foreign_app = Application(
        job_id=other_job.id,
        candidate_id=c_upload.id,
        owner_id=outsider.id,
        stage=ApplicationStage.new,
        ai_status=ProcessingStatus.done,
    )
    db_session.add_all([app1, app2, app3, foreign_app])
    db_session.commit()
    return (
        unit,
        job,
        other_job,
        active_member,
        inactive_member,
        outsider,
        app1,
        app2,
        app3,
        foreign_app,
    )


def test_clone_job_copies_definition_filters_inactive_members_and_enforces_rbac(
    client, db_session, account
):
    account.role = UserRole.lead
    db_session.flush()
    unit, job, _, active_member, inactive_member, outsider, *_ = _seed_t53(db_session, account)

    sign_in(client)
    headers = csrf_headers(client)
    res = client.post(f"/api/v1/jobs/{job.id}/clone", headers=headers)
    assert res.status_code == 201, res.text
    cloned = res.json()
    assert cloned["id"] != str(job.id)
    assert cloned["title"] == "Kỹ sư Dữ liệu giả T53 (Bản sao)"
    assert cloned["status"] == "draft"
    assert cloned["deadline"] is None
    assert cloned["opened_at"] is None
    assert cloned["closed_at"] is None
    assert cloned["description"] == job.description
    assert cloned["must_have"] == ["Python", "SQL"]
    assert cloned["nice_to_have"] == ["dbt"]
    assert cloned["salary_min"] == 25_000_000
    assert cloned["salary_max"] == 40_000_000
    assert cloned["headcount"] == 2
    assert cloned["member_ids"] == [str(active_member.id)]
    assert str(inactive_member.id) not in cloned["member_ids"]

    cloned_row = db_session.get_one(Job, UUID(cloned["id"]))
    assert cloned_row.embedding is not None
    assert (
        db_session.scalar(
            select(func.count()).select_from(Application).where(Application.job_id == cloned_row.id)
        )
        == 0
    )
    audit = db_session.scalar(
        select(AuditLog).where(AuditLog.action == "job.cloned", AuditLog.entity_id == cloned_row.id)
    )
    assert audit is not None
    assert audit.details == {"source_job_id": str(job.id)}

    # Long title (200 chars) clamps cleanly to <= 200 chars with suffix.
    job.title = "A" * 200
    db_session.commit()
    clamped = client.post(f"/api/v1/jobs/{job.id}/clone", headers=headers)
    assert clamped.status_code == 201
    assert len(clamped.json()["title"]) <= 200
    assert clamped.json()["title"].endswith(" (Bản sao)")

    # Inactive hiring unit blocks cloning.
    unit.is_active = False
    db_session.commit()
    inactive_res = client.post(f"/api/v1/jobs/{job.id}/clone", headers=headers)
    assert inactive_res.status_code == 422
    assert inactive_res.json()["error"]["code"] == "INVALID_HIRING_UNIT"
    unit.is_active = True
    db_session.commit()

    # Member recruiter can clone and becomes owner; outsider recruiter gets 403.
    sign_in(client, email=active_member.email, password="synthetic-t53-password")
    mem_res = client.post(f"/api/v1/jobs/{job.id}/clone", headers=csrf_headers(client))
    assert mem_res.status_code == 201
    assert mem_res.json()["owner_id"] == str(active_member.id)

    sign_in(client, email=outsider.email, password="synthetic-t53-password")
    out_res = client.post(f"/api/v1/jobs/{job.id}/clone", headers=csrf_headers(client))
    assert out_res.status_code == 403


def test_bulk_move_isolates_failures_enforces_rejection_reason_and_supports_bulk_undo(
    client, db_session, account
):
    account.role = UserRole.admin
    db_session.flush()
    _, job, _, _, _, _, app1, app2, app3, foreign_app = _seed_t53(db_session, account)

    sign_in(client)
    headers = csrf_headers(client)

    # Validation: empty list and missing rejection reason rejected with 422.
    assert (
        client.post(
            f"/api/v1/jobs/{job.id}/applications/bulk-move",
            json={"application_ids": [], "to_stage": "screening"},
            headers=headers,
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/v1/jobs/{job.id}/applications/bulk-move",
            json={"application_ids": [str(app1.id)], "to_stage": "rejected"},
            headers=headers,
        ).status_code
        == 422
    )
    assert (
        client.post(
            f"/api/v1/jobs/{job.id}/applications/bulk-move",
            json={"application_ids": [str(uuid4()) for _ in range(51)], "to_stage": "screening"},
            headers=headers,
        ).status_code
        == 422
    )

    # Mixed batch: app1 + app2 succeed (deduped), app3 (hired) fails transition, foreign_app 404.
    move_res = client.post(
        f"/api/v1/jobs/{job.id}/applications/bulk-move",
        json={
            "application_ids": [
                str(app1.id),
                str(app1.id),
                str(app2.id),
                str(app3.id),
                str(foreign_app.id),
            ],
            "to_stage": "screening",
        },
        headers=headers,
    )
    assert move_res.status_code == 200, move_res.text
    body = move_res.json()
    assert [item["application_id"] for item in body["succeeded"]] == [str(app1.id), str(app2.id)]
    assert {item["application_id"]: item["code"] for item in body["failed"]} == {
        str(app3.id): "INVALID_STAGE_TRANSITION",
        str(foreign_app.id): "NOT_FOUND",
    }

    # Bulk reject records rejected_reason + rejected_reason_code and NEVER creates emails.
    reject_res = client.post(
        f"/api/v1/jobs/{job.id}/applications/bulk-move",
        json={
            "application_ids": [str(app1.id), str(app2.id)],
            "to_stage": "rejected",
            "rejected_reason": "thiếu kỹ năng",
        },
        headers=headers,
    )
    assert reject_res.status_code == 200, reject_res.text
    assert len(reject_res.json()["succeeded"]) == 2
    db_session.expire_all()
    refreshed1 = db_session.get_one(Application, app1.id)
    assert refreshed1.stage == ApplicationStage.rejected
    assert refreshed1.rejected_reason == "thiếu kỹ năng"
    assert refreshed1.rejected_reason_code == "missing_skills"
    assert db_session.scalar(select(func.count()).select_from(EmailMessage)) == 0

    # Bulk undo restores both back to screening; repeating undo returns UNDO_NOT_AVAILABLE.
    undo_res = client.post(
        f"/api/v1/jobs/{job.id}/applications/bulk-undo",
        json={"application_ids": [str(app1.id), str(app2.id), str(foreign_app.id)]},
        headers=headers,
    )
    assert undo_res.status_code == 200, undo_res.text
    assert len(undo_res.json()["succeeded"]) == 2
    assert undo_res.json()["succeeded"][0]["to_stage"] == "screening"
    assert undo_res.json()["failed"] == [
        {"application_id": str(foreign_app.id), "code": "NOT_FOUND"}
    ]

    repeat_undo = client.post(
        f"/api/v1/jobs/{job.id}/applications/bulk-undo",
        json={"application_ids": [str(app1.id)]},
        headers=headers,
    )
    assert repeat_undo.status_code == 200
    assert repeat_undo.json()["succeeded"] == []
    assert repeat_undo.json()["failed"] == [
        {"application_id": str(app1.id), "code": "UNDO_NOT_AVAILABLE"}
    ]


def test_job_applications_and_export_filter_by_source(client, db_session, account):
    account.role = UserRole.admin
    db_session.flush()
    _, job, *_ = _seed_t53(db_session, account)

    sign_in(client)
    all_rows = client.get(f"/api/v1/jobs/{job.id}/applications").json()
    assert all_rows["total"] == 3
    assert {item["source"] for item in all_rows["items"]} == {"upload", "email", "form"}

    email_only = client.get(f"/api/v1/jobs/{job.id}/applications", params={"source": "email"})
    assert email_only.status_code == 200
    assert email_only.json()["total"] == 1
    assert email_only.json()["items"][0]["candidate_name"] == "Ứng viên Email Giả"
    assert email_only.json()["items"][0]["source"] == "email"

    export_res = client.get(f"/api/v1/jobs/{job.id}/export.xlsx", params={"source": "email"})
    assert export_res.status_code == 200
    wb = load_workbook(BytesIO(export_res.content), data_only=False)
    rows = list(wb["Ứng viên"].values)
    assert len(rows) == 2
    assert rows[1][0] == "Ứng viên Email Giả"
    audit = db_session.scalar(
        select(AuditLog)
        .where(AuditLog.action == "candidate.export", AuditLog.entity_id == job.id)
        .order_by(AuditLog.created_at.desc())
    )
    assert audit is not None
    assert audit.details == {"record_count": 1, "job_id": str(job.id), "source": "email"}


def test_report_rejections_and_sources_excel_exports_and_rbac(client, db_session, account):
    account.role = UserRole.lead
    db_session.flush()
    _, job, _, active_member, _, _, app1, *_ = _seed_t53(db_session, account)
    now = datetime.now(UTC)
    app1.stage = ApplicationStage.rejected
    app1.stage_entered_at = now
    app1.rejected_reason = "thiếu kỹ năng"
    app1.rejected_reason_code = "missing_skills"
    db_session.add_all(
        [
            InboundEmail(
                message_id="<t53-topcv@example.invalid>",
                received_at=now,
                processed_at=now,
                attachment_count=1,
                status="processed",
                channel="topcv",
            ),
            InboundEmail(
                message_id="<t53-ignored@example.invalid>",
                received_at=now,
                processed_at=now,
                attachment_count=0,
                status="ignored",
                channel="linkedin",
            ),
        ]
    )
    db_session.commit()

    sign_in(client)
    period = {"from": "2026-12-01", "to": "2026-12-31"}
    rej = client.get("/api/v1/reports/rejections/export.xlsx", params=period)
    assert rej.status_code == 200
    assert rej.headers["cache-control"] == "no-store"
    assert rej.headers["x-content-type-options"] == "nosniff"
    assert (
        'filename="ly-do-tu-choi-2026-12-01-2026-12-31.xlsx"' in rej.headers["content-disposition"]
    )
    rej_wb = load_workbook(BytesIO(rej.content), data_only=False)
    assert rej_wb.sheetnames == ["Thông tin", "Lý do từ chối"]
    rej_rows = list(rej_wb["Lý do từ chối"].values)
    assert rej_rows[0] == ("Lý do từ chối", "Số hồ sơ", "Tỷ trọng")
    assert any(row[0] == "Thiếu kỹ năng" and row[1] == 1 for row in rej_rows[1:])

    src = client.get("/api/v1/reports/sources/export.xlsx", params=period)
    assert src.status_code == 200
    assert src.headers["cache-control"] == "no-store"
    assert (
        'filename="nguon-email-cv-2026-12-01-2026-12-31.xlsx"' in src.headers["content-disposition"]
    )
    src_wb = load_workbook(BytesIO(src.content), data_only=False)
    assert src_wb.sheetnames == ["Thông tin", "Nguồn email CV"]
    src_rows = list(src_wb["Nguồn email CV"].values)
    assert src_rows[0] == ("Kênh tuyển dụng", "Email có CV hợp lệ", "Email bỏ qua", "Tỷ trọng")
    assert any(row[0] == "TopCV" and row[1] == 1 for row in src_rows[1:])
    assert any(row[0] == "LinkedIn" and row[2] == 1 for row in src_rows[1:])

    # Recruiter is forbidden from mailbox-wide sources export and other recruiters' rejections.
    sign_in(client, email=active_member.email, password="synthetic-t53-password")
    assert client.get("/api/v1/reports/sources/export.xlsx", params=period).status_code == 403
    assert (
        client.get(
            "/api/v1/reports/rejections/export.xlsx",
            params=period | {"recruiter_id": str(account.id)},
        ).status_code
        == 403
    )
    assert client.get("/api/v1/reports/rejections/export.xlsx", params=period).status_code == 200
