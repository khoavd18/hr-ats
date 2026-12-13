"""T58: API & Excel export tests for HiringUnit performance report (KPIs, RBAC, OOXML safety)."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from io import BytesIO

from openpyxl import load_workbook

from app.core.security import hash_password
from app.models import (
    Application,
    Candidate,
    CvFile,
    HiringUnit,
    Interview,
    Job,
    Offer,
    Placement,
    StageEvent,
    User,
)
from app.models.enums import ApplicationStage, HiringUnitKind, JobStatus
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


def test_hiring_units_report_and_excel_export_kpis_rbac_and_formula_safety(
    client, db_session, account
):
    account.role = UserRole.admin
    rec_a = _make_user(db_session, "t58-reca@example.invalid", "HR A", UserRole.recruiter)
    rec_b = _make_user(db_session, "t58-recb@example.invalid", "HR B", UserRole.recruiter)

    unit_client = HiringUnit(
        name="=SUM(A1) Khách hàng Alpha",
        kind=HiringUnitKind.client,
        contact_name="Bí mật khách hàng",
        contact_email="secret-client@example.invalid",
        is_active=True,
    )
    unit_dept = HiringUnit(
        name="Phòng Kỹ thuật Nội bộ",
        kind=HiringUnitKind.department,
        contact_email="secret-dept@example.invalid",
        is_active=True,
    )
    db_session.add_all([unit_client, unit_dept])
    db_session.flush()

    job_client_open = Job(
        hiring_unit_id=unit_client.id,
        title="Backend Lead",
        description="Mô tả giả",
        must_have=["Python"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=rec_a.id,
    )
    job_client_closed = Job(
        hiring_unit_id=unit_client.id,
        title="Frontend Dev",
        description="Mô tả giả",
        must_have=["React"],
        nice_to_have=[],
        status=JobStatus.closed,
        owner_id=rec_a.id,
    )
    job_dept_open = Job(
        hiring_unit_id=unit_dept.id,
        title="QA Engineer",
        description="Mô tả giả",
        must_have=["Playwright"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=rec_b.id,
    )
    db_session.add_all([job_client_open, job_client_closed, job_dept_open])
    db_session.flush()

    cand_1 = Candidate(
        full_name="Ứng viên Giả 1",
        email="cand1@example.invalid",
        retention_until=date.today() + timedelta(days=365),
    )
    cand_2 = Candidate(
        full_name="Ứng viên Giả 2",
        email="cand2@example.invalid",
        retention_until=date.today() + timedelta(days=365),
    )
    db_session.add_all([cand_1, cand_2])
    db_session.flush()

    in_period = datetime(2026, 11, 5, 4, 0, tzinfo=UTC)
    db_session.add(
        CvFile(
            candidate_id=cand_1.id,
            job_id=job_client_open.id,
            uploaded_by=rec_a.id,
            mime_type="application/pdf",
            size_bytes=1234,
            sha256="a" * 64,
            created_at=in_period,
        )
    )
    app_1 = Application(
        candidate_id=cand_1.id,
        job_id=job_client_open.id,
        owner_id=rec_a.id,
        stage=ApplicationStage.hired,
    )
    app_2 = Application(
        candidate_id=cand_2.id,
        job_id=job_dept_open.id,
        owner_id=rec_b.id,
        stage=ApplicationStage.submitted,
    )
    db_session.add_all([app_1, app_2])
    db_session.flush()

    db_session.add_all(
        [
            StageEvent(
                application_id=app_1.id,
                from_stage=ApplicationStage.screening,
                to_stage=ApplicationStage.submitted,
                actor_id=rec_a.id,
                occurred_at=in_period,
            ),
            StageEvent(
                application_id=app_2.id,
                from_stage=ApplicationStage.screening,
                to_stage=ApplicationStage.submitted,
                actor_id=rec_b.id,
                occurred_at=in_period,
            ),
            Interview(
                application_id=app_1.id,
                round=1,
                scheduled_at=in_period,
                duration_minutes=60,
                result="pass",
            ),
            Interview(
                application_id=app_1.id,
                round=2,
                scheduled_at=in_period + timedelta(hours=2),
                duration_minutes=60,
                result="pass",
            ),
            Offer(
                application_id=app_1.id,
                salary=35_000_000,
                status="sent",
                sent_at=in_period,
            ),
            Placement(
                application_id=app_1.id,
                start_date=date(2026, 12, 1),
                fee_amount=25_000_000,
                created_at=in_period,
            ),
        ]
    )
    db_session.commit()

    query = "from=2026-11-01&to=2026-11-11"
    sign_in(client)
    res = client.get(f"/api/v1/reports/hiring-units?{query}")
    assert res.status_code == 200
    assert res.headers["cache-control"] == "no-store"
    assert res.headers["x-content-type-options"] == "nosniff"
    assert "secret-client@example.invalid" not in res.text
    assert "Bí mật khách hàng" not in res.text

    body = res.json()
    assert body["period"]["definition_status"] == "draft"
    by_id = {row["hiring_unit_id"]: row for row in body["items"]}
    alpha = by_id[str(unit_client.id)]
    assert alpha["kind"] == "client"
    assert alpha["open_jobs"] == 1
    assert alpha["total_jobs"] == 2
    assert alpha["new_cvs"] == 1
    assert alpha["submitted"] == 1
    assert alpha["interviews"] == 2
    assert alpha["offers"] == 1
    assert alpha["placements"] == 1
    assert alpha["interview_to_offer_rate"] == 0.5
    assert alpha["placement_revenue"]["amount"] == 25_000_000

    dept = by_id[str(unit_dept.id)]
    assert dept["open_jobs"] == 1
    assert dept["submitted"] == 1
    assert dept["interviews"] == 0
    assert dept["interview_to_offer_rate"] is None
    assert dept["placement_revenue"]["amount"] is None

    # Excel export checks headers, workbook structure, and OOXML formula injection protection.
    xls_res = client.get(f"/api/v1/reports/hiring-units/export.xlsx?{query}")
    assert xls_res.status_code == 200
    assert xls_res.headers["cache-control"] == "no-store"
    assert xls_res.headers["x-content-type-options"] == "nosniff"
    wb = load_workbook(BytesIO(xls_res.content), data_only=False)
    assert wb.sheetnames == ["Thông tin", "Hiệu suất đơn vị tuyển"]
    ws = wb["Hiệu suất đơn vị tuyển"]
    assert ws["A2"].data_type == "s"
    assert ws["A2"].value == "=SUM(A1) Khách hàng Alpha"
    assert not any(cell.data_type == "f" for sheet in wb for row in sheet for cell in row)

    # Admin filtering by rec_a scopes jobs and metrics strictly to rec_a.
    admin_rec_a = client.get(f"/api/v1/reports/hiring-units?{query}&recruiter_id={rec_a.id}")
    assert admin_rec_a.status_code == 200
    assert [row["hiring_unit_id"] for row in admin_rec_a.json()["items"]] == [str(unit_client.id)]

    # Recruiter scope: rec_a sees only unit_client, cannot filter by rec_b, and out-of-scope
    # hiring_unit_id returns an empty list without leaking private unit names.
    sign_in(client, email=rec_a.email)
    rec_res = client.get(f"/api/v1/reports/hiring-units?{query}")
    assert rec_res.status_code == 200
    assert [row["hiring_unit_id"] for row in rec_res.json()["items"]] == [str(unit_client.id)]
    out_of_scope_unit = client.get(
        f"/api/v1/reports/hiring-units?{query}&hiring_unit_id={unit_dept.id}"
    )
    assert out_of_scope_unit.status_code == 200
    assert out_of_scope_unit.json()["items"] == []
    assert "Phòng Kỹ thuật Nội bộ" not in out_of_scope_unit.text
    assert (
        client.get(f"/api/v1/reports/hiring-units?{query}&recruiter_id={rec_b.id}").status_code
        == 403
    )
