"""Reviewed report workflow against PostgreSQL; only provider/queue boundaries are faked."""

from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from threading import Event
from uuid import UUID, uuid4

import pytest
from alembic import command
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    AuditLog,
    CvFile,
    EmailMessage,
    IntegrationEvent,
    User,
    UserRole,
    WebhookEndpoint,
)
from app.models.report_approvals import SNAPSHOT_KEYS, ReportDelivery, ReportDraft
from app.services import report_approvals as service
from app.services.integration_events import PATHS
from app.services.integration_tokens import SERVICE_SCOPES, issue_token
from app.workers import reports, tasks
from tests.auth_helpers import csrf_headers, sign_in
from tests.conftest import migration_config

BASE = "/api/v1/report-drafts"
NOW = datetime(2026, 12, 9, 11, tzinfo=UTC)
ZERO = {key: 0 for key in SNAPSHOT_KEYS}


@pytest.fixture
def queue(monkeypatch):
    calls = []
    monkeypatch.setattr(reports.generate_report_draft, "apply_async", lambda **kw: calls.append(kw))
    return calls


@pytest.fixture
def runtime(db_session, monkeypatch, queue):
    @contextmanager
    def worker_session():
        yield db_session

    monkeypatch.setattr(tasks, "worker_session", worker_session)
    return queue


def create(client, **overrides):
    response = client.post(
        BASE,
        json={"kind": "daily", "report_date": "2026-12-09", **overrides},
        headers=csrf_headers(client),
    )
    assert response.status_code == 202, response.text
    return response.json()


def ready(client, db_session):
    row = create(client)
    assert service.generate_draft(UUID(row["id"])) is True
    db_session.expire_all()
    response = client.get(f"{BASE}/{row['id']}")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ready"
    return response.json()


@pytest.mark.parametrize("role", [UserRole.admin, UserRole.lead, UserRole.recruiter])
def test_manager_scope_and_no_store(client, account, db_session, queue, role):
    account.role = role
    db_session.commit()
    assert sign_in(client).status_code == 200
    expected = 403 if role == UserRole.recruiter else 200
    for path in (BASE, BASE + "/options"):
        response = client.get(path)
        assert response.status_code == expected
        if expected == 200:
            assert response.headers["cache-control"] == "no-store"
    response = client.post(BASE, json={"kind": "daily"}, headers=csrf_headers(client))
    assert response.status_code == (403 if role == UserRole.recruiter else 202)
    if role == UserRole.recruiter:
        assert db_session.scalar(select(func.count()).select_from(ReportDraft)) == 0


def test_anonymous_csrf_and_validation(client, account, queue):
    assert client.get(BASE).status_code == 401
    assert sign_in(client).status_code == 200
    assert client.post(BASE, json={"kind": "daily"}).status_code == 403
    for body in ({"kind": "monthly"}, {"kind": "daily", "snapshot": ZERO}):
        assert client.post(BASE, json=body, headers=csrf_headers(client)).status_code == 422
    assert client.get(BASE + "?page=0").status_code == 422
    assert client.get(BASE + "?page_size=101").status_code == 422
    assert client.get(BASE + "/" + str(uuid4())).status_code == 404
    for report_date in ("0001-01-01", "9999-12-31", "2026-12-09T00:00:00"):
        response = client.post(
            BASE, json={"kind": "daily", "report_date": report_date}, headers=csrf_headers(client)
        )
        assert response.status_code == 422


def test_options_only_active_managers(client, account, db_session, queue):
    managers = []
    for role, active in (
        (UserRole.lead, True),
        (UserRole.recruiter, True),
        (UserRole.admin, False),
    ):
        row = User(
            email=f"synthetic-{uuid4().hex}@example.invalid",
            full_name="Quản lý giả",
            role=role,
            is_active=active,
            password_hash="synthetic-unused",
        )
        db_session.add(row)
        managers.append(row)
    db_session.add(WebhookEndpoint(id=uuid4(), path=PATHS["daily-report"], enabled=True))
    db_session.commit()
    sign_in(client)
    response = client.get(BASE + "/options")
    assert response.status_code == 200
    assert {item["id"] for item in response.json()["email_recipients"]} == {
        str(account.id),
        str(managers[0].id),
    }
    # Endpoint configuration alone is insufficient while the global transport is off.
    assert response.json()["telegram_enabled"] is False


def test_create_period_reuse_snapshot_and_no_delivery_before_approval(
    client, account, db_session, runtime, email_outbox
):
    sign_in(client)
    first = create(client)
    second = create(client)
    assert first["id"] == second["id"]
    assert first["status"] == "pending" and first["revision"] == 1
    assert first["snapshot"] == ZERO and first["definition_status"] == "draft"
    assert first["as_of"] == "2026-12-09T11:00:00Z"
    assert first["from_date"] == "2026-12-09" and first["to_date"] == "2026-12-10"
    assert first["deliveries"] == []
    assert runtime == [{"args": [first["id"]]}, {"args": [first["id"]]}]
    assert service.generate_draft(UUID(first["id"])) is True
    assert service.generate_draft(UUID(first["id"])) is False
    assert client.get(BASE).json()["total"] == 1
    assert db_session.scalar(select(func.count()).select_from(EmailMessage)) == 0
    assert db_session.scalar(select(func.count()).select_from(IntegrationEvent)) == 0
    assert db_session.scalar(select(func.count()).select_from(ReportDelivery)) == 0
    assert email_outbox == []
    weekly = create(client, kind="weekly")
    assert (weekly["from_date"], weekly["to_date"]) == ("2026-11-30", "2026-12-07")


def test_edits_revisions_regeneration_and_guard(client, account, db_session, runtime):
    sign_in(client)
    row = ready(client, db_session)
    path = BASE + "/" + row["id"]
    response = client.patch(
        path,
        json={"expected_revision": 1, "text": "Cần xem lại tiến độ trong kỳ."},
        headers=csrf_headers(client),
    )
    assert response.status_code == 200, response.text
    edited = response.json()
    assert edited["revision"] == 2 and edited["text"] != edited["ai_text"]
    assert edited["ai_text"] == row["ai_text"]
    assert (
        client.patch(
            path,
            json={"expected_revision": 1, "text": "Nội dung cũ."},
            headers=csrf_headers(client),
        ).status_code
        == 409
    )
    for text in ("Liên hệ synthetic@example.invalid", "<script>bad</script>", "x" * 2001):
        assert (
            client.patch(
                path, json={"expected_revision": 2, "text": text}, headers=csrf_headers(client)
            ).status_code
            == 422
        )
    regenerated = client.post(
        path + "/regenerate", json={"expected_revision": 2}, headers=csrf_headers(client)
    )
    assert regenerated.status_code == 202
    assert regenerated.json()["revision"] == 3 and regenerated.json()["text"] is None
    assert (
        client.post(
            path + "/approve",
            json={"expected_revision": 3, "email_recipient_ids": [str(account.id)]},
            headers=csrf_headers(client),
        ).status_code
        == 409
    )


def test_approval_is_frozen_and_replay_does_not_duplicate(
    client, account, db_session, runtime, monkeypatch, email_outbox
):
    from app.workers.email import send_email_message

    published = []
    monkeypatch.setattr(
        send_email_message, "apply_async", lambda **kwargs: published.append(kwargs)
    )
    sign_in(client)
    row = ready(client, db_session)
    path = BASE + "/" + row["id"]
    body = {
        "expected_revision": 1,
        "email_recipient_ids": [str(account.id)],
        "send_telegram": False,
    }
    response = client.post(path + "/approve", json=body, headers=csrf_headers(client))
    assert response.status_code == 200, response.text
    frozen = response.json()
    assert frozen["status"] == "approved" and frozen["approved_revision"] == 1
    assert frozen["approved_by"] == str(account.id) and frozen["approved_at"]
    assert len(frozen["deliveries"]) == 1 and frozen["deliveries"][0]["recipient_id"] == str(
        account.id
    )
    replay = client.post(path + "/approve", json=body, headers=csrf_headers(client))
    assert replay.status_code == 200 and replay.json() == frozen
    assert db_session.scalar(select(func.count()).select_from(ReportDelivery)) == 1
    assert db_session.scalar(select(func.count()).select_from(EmailMessage)) == 1
    # Same approval can republish the queued checkpoint after a producer crash;
    # persistent targets remain unique and the SMTP worker deduplicates sends.
    assert len(published) == 2 and published[0] == published[1]
    assert email_outbox == []
    assert (
        client.post(
            path + "/approve", json={**body, "send_telegram": True}, headers=csrf_headers(client)
        ).status_code
        == 409
    )
    assert (
        client.patch(
            path,
            json={"expected_revision": 1, "text": "Chỉnh sửa sau duyệt."},
            headers=csrf_headers(client),
        ).status_code
        == 409
    )
    assert (
        client.post(
            path + "/regenerate", json={"expected_revision": 1}, headers=csrf_headers(client)
        ).status_code
        == 409
    )
    audit = list(db_session.scalars(select(AuditLog).where(AuditLog.entity == "report_draft")))
    assert sum(item.action == "report.approved" for item in audit) == 1
    assert all(
        frozen["text"] not in str(item.details) and account.email not in str(item.details)
        for item in audit
    )


@pytest.mark.parametrize("change", ["role", "inactive", "missing"])
def test_approval_rechecks_recipient_permissions(client, account, db_session, runtime, change):
    target = User(
        email="synthetic-target@example.invalid",
        full_name="Người nhận giả",
        role=UserRole.lead,
        password_hash="synthetic-unused",
    )
    db_session.add(target)
    db_session.commit()
    sign_in(client)
    row = ready(client, db_session)
    target_id = target.id
    if change == "role":
        target.role = UserRole.recruiter
    elif change == "inactive":
        target.is_active = False
    else:
        target_id = uuid4()
    db_session.commit()
    response = client.post(
        f"{BASE}/{row['id']}/approve",
        json={"expected_revision": 1, "email_recipient_ids": [str(target_id)]},
        headers=csrf_headers(client),
    )
    assert response.status_code == 409
    assert db_session.scalar(select(func.count()).select_from(ReportDelivery)) == 0
    assert db_session.get(ReportDraft, UUID(row["id"])).status == "ready"


def test_invalid_approval_targets(client, account, db_session, runtime):
    sign_in(client)
    row = ready(client, db_session)
    for body in (
        {"expected_revision": 1},
        {"expected_revision": 1, "email_recipient_ids": [str(account.id)] * 2},
        {"expected_revision": 1, "email_recipient_ids": [str(uuid4()) for _ in range(51)]},
        {"expected_revision": True, "email_recipient_ids": [str(account.id)]},
        {
            "expected_revision": 1,
            "email_recipient_ids": [str(account.id)],
            "to_email": "synthetic@example.invalid",
        },
    ):
        assert (
            client.post(
                f"{BASE}/{row['id']}/approve", json=body, headers=csrf_headers(client)
            ).status_code
            == 422
        )
    disabled = client.post(
        f"{BASE}/{row['id']}/approve",
        json={"expected_revision": 1, "send_telegram": True},
        headers=csrf_headers(client),
    )
    assert disabled.status_code == 409
    assert db_session.get(ReportDraft, UUID(row["id"])).status == "ready"
    assert db_session.scalar(select(func.count()).select_from(ReportDelivery)) == 0


def test_generation_failure_has_no_content_or_delivery_leak(
    client, account, db_session, runtime, monkeypatch, caplog
):
    import hr_ats_ai.report_narrative as narrative

    sign_in(client)
    row = create(client)

    def failed(snapshot):
        assert snapshot == ZERO and set(snapshot) == set(SNAPSHOT_KEYS)
        raise RuntimeError("synthetic-private-provider-payload")

    monkeypatch.setattr(narrative, "generate_report_narrative", failed)
    assert service.generate_draft(UUID(row["id"])) is True
    db_session.expire_all()
    failed_row = client.get(f"{BASE}/{row['id']}").json()
    assert failed_row["status"] == "failed" and failed_row["text"] is None
    assert "synthetic-private-provider-payload" not in caplog.text + str(failed_row)
    assert db_session.scalar(select(func.count()).select_from(ReportDelivery)) == 0
    assert service.generate_draft(UUID(row["id"])) is False


def test_real_snapshot_is_count_only_and_stays_frozen(
    client, account, db_session, runtime, monkeypatch
):
    import hr_ats_ai.report_narrative as narrative

    private_marker = "Tài liệu giả riêng tư không gửi cho AI"
    db_session.add(
        CvFile(
            created_at=NOW,
            mime_type="application/pdf",
            size_bytes=1,
            original_filename="synthetic-private-cv.pdf",
            extracted_text=private_marker,
            uploaded_by=account.id,
        )
    )
    db_session.commit()
    sign_in(client)
    first = create(client)
    assert first["snapshot"] == {**ZERO, "new_cvs": 1}
    db_session.add(
        CvFile(created_at=NOW, mime_type="application/pdf", size_bytes=1, uploaded_by=account.id)
    )
    db_session.commit()
    assert create(client)["snapshot"] == first["snapshot"]
    original = narrative.generate_report_narrative
    seen = []

    def provider(snapshot):
        seen.append(snapshot)
        assert all(type(value) is int for value in snapshot.values())
        return original(snapshot)

    monkeypatch.setattr(narrative, "generate_report_narrative", provider)
    assert service.generate_draft(UUID(first["id"])) is True
    assert seen == [{**ZERO, "new_cvs": 1}]
    assert private_marker not in str(seen)


@pytest.mark.parametrize(
    "snapshot",
    [
        {**ZERO, "new_cvs": True},
        {**ZERO, "new_cvs": -1},
        {**ZERO, "new_cvs": "1"},
        {**ZERO, "new_cvs": 1.5},
        {**ZERO, "private_name": "synthetic"},
        {"new_cvs": 0},
    ],
)
def test_database_rejects_non_count_snapshot(db_session, snapshot):
    with pytest.raises(IntegrityError), db_session.begin_nested():
        db_session.add(
            ReportDraft(
                kind="daily",
                from_date=date(2026, 12, 9),
                to_date=date(2026, 12, 10),
                as_of=NOW,
                snapshot=snapshot,
            )
        )
        db_session.flush()


def test_new_service_scope_can_be_issued_and_database_accepts_all_five(db_session, account):
    assert "reports:deliver" in SERVICE_SCOPES and "jobs:publish" in SERVICE_SCOPES
    assert len(SERVICE_SCOPES) == 6
    token_id, raw = issue_token(
        db_session, account.id, list(SERVICE_SCOPES), datetime.now(UTC) + timedelta(days=1)
    )
    db_session.flush()
    assert token_id and raw.startswith("atsint_")


def test_concurrent_generation_claim_and_regenerate_does_not_keep_db_locks(
    empty_engine, monkeypatch
):
    import hr_ats_ai.report_narrative as narrative

    with empty_engine.begin() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    with Session(empty_engine) as session:
        manager = User(
            email="synthetic-manager@example.invalid",
            full_name="Quản lý giả",
            role=UserRole.admin,
            password_hash="synthetic-unused",
        )
        session.add(manager)
        session.commit()
        row, created = service.schedule_draft(session, "daily", NOW)
        assert created
        report_id, actor_id = row.id, manager.id

    @contextmanager
    def worker_session():
        with Session(empty_engine) as session:
            yield session

    monkeypatch.setattr(tasks, "worker_session", worker_session)
    entered, released = Event(), Event()
    original = narrative.generate_report_narrative

    def provider(snapshot):
        entered.set()
        assert released.wait(10)
        return original(snapshot)

    monkeypatch.setattr(narrative, "generate_report_narrative", provider)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(service.generate_draft, report_id)
        assert entered.wait(10)
        # A duplicate worker cannot call the provider a second time.
        assert pool.submit(service.generate_draft, report_id).result(10) is False
        with Session(empty_engine) as session:
            row = session.scalar(
                select(ReportDraft).where(ReportDraft.id == report_id).with_for_update(nowait=True)
            )
            assert row.status == "generating" and row.revision == 1
            row.status, row.revision = "pending", 2
            session.commit()
        released.set()
        assert first.result(10) is False
    monkeypatch.setattr(narrative, "generate_report_narrative", original)
    assert service.generate_draft(report_id) is True
    with Session(empty_engine) as session:
        row = session.get(ReportDraft, report_id)
        assert row.status == "ready" and row.revision == 2
        assert row.snapshot == ZERO
        assert session.get(User, actor_id) is not None


def test_concurrent_producers_reuse_one_committed_draft(empty_engine):
    with empty_engine.begin() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    with Session(empty_engine) as session:
        session.add(
            User(
                email="synthetic-schedule@example.invalid",
                full_name="Quản lý giả",
                role=UserRole.admin,
                password_hash="synthetic-unused",
            )
        )
        session.commit()

    def run():
        with Session(empty_engine) as session:
            row, created = service.schedule_draft(session, "daily", NOW)
            return row.id, created

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [pool.submit(run) for _ in range(2)]
        results = [future.result(20) for future in futures]
    assert results[0][0] == results[1][0]
    assert sorted(created for _, created in results) == [False, True]
    with Session(empty_engine) as session:
        assert session.scalar(select(func.count()).select_from(ReportDraft)) == 1
