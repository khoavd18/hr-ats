"""T59: API & Excel export tests for Placements Hub (filters, summary, RBAC, OOXML, audit)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from io import BytesIO
from zoneinfo import ZoneInfo

from openpyxl import load_workbook
from sqlalchemy import select

from app.core.security import hash_password
from app.models import (
    Application,
    AuditLog,
    Candidate,
    HiringUnit,
    Job,
    Offer,
    Placement,
    User,
)
from app.models.enums import ApplicationStage, HiringUnitKind, JobStatus
from app.models.users import UserRole
from tests.auth_helpers import PASSWORD, sign_in

VIETNAM = ZoneInfo("Asia/Ho_Chi_Minh")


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


def test_placements_hub_filters_summary_rbac_excel_and_audit(client, db_session, account):
    account.role = UserRole.admin
    rec_a = _make_user(db_session, "t59-reca@example.invalid", "HR Alpha", UserRole.recruiter)
    rec_b = _make_user(db_session, "t59-recb@example.invalid", "HR Beta", UserRole.recruiter)

    today = datetime.now(VIETNAM).date()

    unit_client = HiringUnit(
        name="=SUM(A1) Khách hàng Sao Mai",
        kind=HiringUnitKind.client,
        contact_name="Liên hệ bí mật",
        contact_email="unit-secret@example.invalid",
        is_active=True,
    )
    unit_dept = HiringUnit(
        name="Khối Sản phẩm Nội bộ",
        kind=HiringUnitKind.department,
        contact_email="dept-secret@example.invalid",
        is_active=True,
    )
    db_session.add_all([unit_client, unit_dept])
    db_session.flush()

    job_a = Job(
        hiring_unit_id=unit_client.id,
        title="Kỹ sư Backend Senior",
        description="Mô tả giả",
        must_have=["Python"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=rec_a.id,
    )
    job_b = Job(
        hiring_unit_id=unit_dept.id,
        title="Chuyên viên QA",
        description="Mô tả giả",
        must_have=["Playwright"],
        nice_to_have=[],
        status=JobStatus.open,
        owner_id=rec_b.id,
    )
    db_session.add_all([job_a, job_b])
    db_session.flush()

    cand_expiring = Candidate(
        full_name='=HYPERLINK("https://x.invalid","Ứng viên Sắp Hết")',
        email="cand-expiring@example.invalid",
        phone="0900111222",
        retention_until=today + timedelta(days=365),
    )
    cand_expired = Candidate(
        full_name="Ứng viên Quá Hạn",
        email="cand-expired@example.invalid",
        phone="0900333444",
        retention_until=today + timedelta(days=365),
    )
    cand_completed = Candidate(
        full_name="Ứng viên Hoàn Tất",
        email="cand-done@example.invalid",
        phone="0900555666",
        retention_until=today + timedelta(days=365),
    )
    db_session.add_all([cand_expiring, cand_expired, cand_completed])
    db_session.flush()

    app_1 = Application(
        candidate_id=cand_expiring.id,
        job_id=job_a.id,
        owner_id=rec_a.id,
        stage=ApplicationStage.hired,
    )
    app_2 = Application(
        candidate_id=cand_expired.id,
        job_id=job_a.id,
        owner_id=rec_a.id,
        stage=ApplicationStage.hired,
    )
    app_3 = Application(
        candidate_id=cand_completed.id,
        job_id=job_b.id,
        owner_id=rec_b.id,
        stage=ApplicationStage.hired,
    )
    db_session.add_all([app_1, app_2, app_3])
    db_session.flush()

    sent_at = datetime.now(UTC) - timedelta(days=30)
    db_session.add_all(
        [
            Offer(
                application_id=app_1.id,
                salary=45_000_000,
                status="accepted",
                sent_at=sent_at,
            ),
            Placement(
                application_id=app_1.id,
                start_date=today - timedelta(days=45),
                fee_amount=30_000_000,
                guarantee_until=today + timedelta(days=5),
                status="active",
            ),
            Placement(
                application_id=app_2.id,
                start_date=today - timedelta(days=90),
                fee_amount=None,
                guarantee_until=today - timedelta(days=3),
                status="active",
            ),
            Placement(
                application_id=app_3.id,
                start_date=today - timedelta(days=120),
                fee_amount=20_000_000,
                guarantee_until=today - timedelta(days=30),
                status="completed",
            ),
        ]
    )
    db_session.commit()

    sign_in(client)
    res = client.get("/api/v1/placements?mine=false")
    assert res.status_code == 200
    assert res.headers["cache-control"] == "no-store"
    assert res.headers["x-content-type-options"] == "nosniff"
    for forbidden in (
        "cand-expiring@example.invalid",
        "0900111222",
        "unit-secret@example.invalid",
        "Liên hệ bí mật",
    ):
        assert forbidden not in res.text

    body = res.json()
    assert body["total"] == 3
    assert body["summary"] == {
        "total_count": 3,
        "active_count": 2,
        "completed_count": 1,
        "left_in_guarantee_count": 0,
        "expiring_soon_count": 1,
        "total_fee_amount": 50_000_000,
        "known_fee_count": 2,
        "missing_fee_count": 1,
    }
    by_app = {item["application_id"]: item for item in body["items"]}
    item_1 = by_app[str(app_1.id)]
    assert item_1["offer_salary"] == 45_000_000
    assert item_1["guarantee_days_left"] == 5
    assert item_1["guarantee_alert"] == "expiring"
    assert item_1["hiring_unit_name"] == "=SUM(A1) Khách hàng Sao Mai"

    item_2 = by_app[str(app_2.id)]
    assert item_2["guarantee_days_left"] == -3
    assert item_2["guarantee_alert"] == "expired"

    # Guarantee filters & search wildcard safety & invalid date range.
    expiring_res = client.get("/api/v1/placements?mine=false&guarantee_state=expiring")
    assert expiring_res.status_code == 200
    assert [row["application_id"] for row in expiring_res.json()["items"]] == [str(app_1.id)]

    expired_res = client.get("/api/v1/placements?mine=false&guarantee_state=expired")
    assert expired_res.status_code == 200
    assert [row["application_id"] for row in expired_res.json()["items"]] == [str(app_2.id)]

    wildcard_res = client.get("/api/v1/placements?mine=false&q=%25")
    assert wildcard_res.status_code == 200
    assert wildcard_res.json()["total"] == 0

    bad_range = client.get(
        f"/api/v1/placements?mine=false&from={today.isoformat()}&to={today.isoformat()}"
    )
    assert bad_range.status_code == 422

    # Excel export checks OOXML formula safety, zero contact PII, and metadata-only audit log.
    xls_res = client.get("/api/v1/placements/export.xlsx?mine=false")
    assert xls_res.status_code == 200
    assert xls_res.headers["cache-control"] == "no-store"
    assert xls_res.headers["x-content-type-options"] == "nosniff"
    wb = load_workbook(BytesIO(xls_res.content), data_only=False)
    assert wb.sheetnames == ["Thông tin", "Danh sách nhận việc"]
    ws = wb["Danh sách nhận việc"]
    assert ws["A2"].data_type == "s"
    assert ws["C2"].data_type == "s"
    assert not any(cell.data_type == "f" for sheet in wb for row in sheet for cell in row)
    flat_values = " ".join(
        str(cell.value) for sheet in wb for row in sheet for cell in row if cell.value is not None
    )
    assert "cand-expiring@example.invalid" not in flat_values
    assert "unit-secret@example.invalid" not in flat_values
    assert "0900111222" not in flat_values

    audit_row = db_session.scalar(
        select(AuditLog)
        .where(AuditLog.action == "candidate.export", AuditLog.entity == "placement")
        .order_by(AuditLog.occurred_at.desc())
    )
    assert audit_row is not None
    assert audit_row.details == {"record_count": 3, "scope": "placements"}

    # Recruiter RBAC: rec_a sees only job_a placements even when mine=false.
    sign_in(client, email=rec_a.email)
    rec_res = client.get("/api/v1/placements?mine=false")
    assert rec_res.status_code == 200
    assert rec_res.json()["total"] == 2
    assert "Ứng viên Hoàn Tất" not in rec_res.text
    assert "Khối Sản phẩm Nội bộ" not in rec_res.text
