"""Approved report delivery on PostgreSQL; SMTP/webhook transport stays synthetic."""

from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from html import unescape
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.core.config import Settings
from app.core.errors import AppError
from app.models import AuditLog, EmailMessage, IntegrationEvent, User, WebhookEndpoint
from app.models.report_approvals import ReportDelivery, ReportDraft
from app.models.users import UserRole
from app.schemas.report_approvals import ApproveReport
from app.services import report_approvals, report_delivery
from app.services.integration_events import PATHS
from app.services.integration_tokens import issue_token
from app.services.report_delivery import dispatch_deliveries as dispatch_report_deliveries
from app.workers import email, integration_webhooks, reports

NOW = datetime(2026, 12, 9, 11, tzinfo=UTC)
SNAPSHOT = {
    "new_cvs": 5,
    "screened": 4,
    "submitted": 3,
    "interviews": 2,
    "offers": 1,
    "placements": 1,
    "overdue_jobs": 2,
}
REVIEWED_TEXT = "Đã đối chiếu 5 CV mới. Cần xác nhận tiến độ phỏng vấn và bước tiếp theo."


@pytest.fixture
def runtime(db_session, monkeypatch):
    @contextmanager
    def session():
        yield db_session

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return NOW.astimezone(tz or UTC)

    settings = Settings(
        _env_file=None,
        integration_webhooks_enabled=True,
        integration_webhook_origin="http://127.0.0.1:5678",
        integration_webhook_secret="synthetic-t45-report-delivery-key-32-chars",
    )
    dispatch = report_delivery.dispatch_deliveries
    monkeypatch.setattr(report_delivery, "dispatch_deliveries", lambda *args: None)
    monkeypatch.setattr(report_delivery, "get_settings", lambda: settings)
    for module in (report_delivery, report_approvals, email):
        monkeypatch.setattr(module, "datetime", Clock)
    monkeypatch.setattr(email, "worker_session", session)
    webhook_calls = []
    monkeypatch.setattr(
        integration_webhooks.deliver_integration_webhooks,
        "delay",
        lambda: webhook_calls.append("dispatch"),
    )
    return dispatch, webhook_calls


@pytest.fixture
def recipient(db_session, account):
    row = User(
        email="report-lead@example.invalid",
        full_name="Quản lý nhận báo cáo giả",
        password_hash=account.password_hash,
        role=UserRole.lead,
    )
    db_session.add(row)
    db_session.commit()
    return row


@pytest.fixture
def draft(db_session, account, runtime):
    row = ReportDraft(
        kind="daily",
        from_date=date(2026, 12, 9),
        to_date=date(2026, 12, 10),
        as_of=NOW,
        snapshot=SNAPSHOT.copy(),
        status="ready",
        text=REVIEWED_TEXT,
        ai_text="Báo cáo ghi nhận CV mới trong kỳ.",
        ai_model="fake-v1",
        ai_prompt_version="v1",
        created_by=account.id,
    )
    db_session.add(row)
    db_session.commit()
    return row


def approve_email(session, account, draft, recipient):
    body = ApproveReport(expected_revision=draft.revision, email_recipient_ids=[recipient.id])
    report_approvals.approve(session, account, draft.id, body)
    return session.scalars(select(ReportDelivery).where(ReportDelivery.report_id == draft.id)).one()


def approve_telegram(session, account, draft):
    session.add(WebhookEndpoint(id=uuid4(), path=PATHS["daily-report"], enabled=True))
    session.commit()
    report_approvals.approve(
        session, account, draft.id, ApproveReport(expected_revision=1, send_telegram=True)
    )
    return session.scalars(select(ReportDelivery).where(ReportDelivery.report_id == draft.id)).one()


def checkpoint(message):
    return str(message.id), message.message_id, message.scheduled_for.isoformat()


def claim_body(delivery, *, revision=1):
    return report_delivery.ReportClaim(delivery_id=delivery.integration_event_id, revision=revision)


def test_ready_report_cannot_prepare_or_send_before_explicit_approval(
    db_session, account, recipient, draft, runtime, email_outbox
):
    with pytest.raises(AppError) as caught:
        report_delivery.prepare_deliveries(db_session, draft, account, [recipient.id], False)
    assert caught.value.code == "REPORT_NOT_APPROVED"
    runtime[0](db_session, draft.id)
    assert email_outbox == []
    assert db_session.scalar(select(func.count()).select_from(EmailMessage)) == 0
    assert db_session.scalar(select(func.count()).select_from(ReportDelivery)) == 0
    assert draft.status == "ready" and draft.approved_at is None


def test_approved_email_sends_exact_reviewed_snapshot_and_persists_receipt_once(
    db_session, account, recipient, draft, runtime, email_outbox
):
    delivery = approve_email(db_session, account, draft, recipient)
    message = db_session.get_one(EmailMessage, delivery.email_message_id)
    frozen = checkpoint(message)
    assert email_outbox == [] and delivery.status == "queued"
    assert draft.approved_by == account.id and draft.approved_revision == 1
    runtime[0](db_session, draft.id)
    db_session.refresh(delivery)
    assert len(email_outbox) == 1 and delivery.status == "sent"
    assert delivery.sent_at == message.sent_at and delivery.sent_at is not None
    assert delivery.last_error_code is None
    mail = email_outbox[0]
    assert str(mail["To"]) == recipient.email and str(mail["Message-ID"]) == frozen[1]
    html = mail.get_body(preferencelist=("html",)).get_content().strip()
    assert html == message.body_html
    assert report_delivery.report_message(draft) in unescape(html)
    assert REVIEWED_TEXT in html and draft.ai_text not in html
    assert "CV mới: 5" in html and "Lịch phỏng vấn: 2" in html
    assert "Bản nháp — chưa được duyệt" in html
    email.send_email_message.run(*frozen)
    runtime[0](db_session, draft.id)
    assert len(email_outbox) == 1
    audit = db_session.scalars(select(AuditLog).where(AuditLog.action == "report.approved")).one()
    assert REVIEWED_TEXT not in str(audit.details)


@pytest.mark.parametrize(
    "change",
    [
        "recipient_role",
        "recipient_inactive",
        "recipient_email",
        "approver_role",
        "approver_inactive",
    ],
)
def test_email_rechecks_recipient_and_approver_before_smtp(
    db_session, account, recipient, draft, runtime, email_outbox, change
):
    delivery = approve_email(db_session, account, draft, recipient)
    message = db_session.get_one(EmailMessage, delivery.email_message_id)
    args = checkpoint(message)
    if change == "recipient_role":
        recipient.role = UserRole.recruiter
    elif change == "recipient_inactive":
        recipient.is_active = False
    elif change == "recipient_email":
        recipient.email = "changed-report@example.invalid"
    elif change == "approver_role":
        account.role = UserRole.recruiter
    else:
        account.is_active = False
    db_session.commit()
    email.send_email_message.run(*args)
    db_session.refresh(delivery)
    assert email_outbox == [] and message.status == "failed"
    assert message.scheduled_for is None and delivery.status == "failed"
    assert delivery.last_error_code == "REPORT_EMAIL_FAILED"


@pytest.mark.parametrize("field", ["subject", "body_html", "message_id"])
def test_email_tampering_cannot_change_approved_delivery(
    db_session, account, recipient, draft, runtime, email_outbox, field
):
    delivery = approve_email(db_session, account, draft, recipient)
    message = db_session.get_one(EmailMessage, delivery.email_message_id)
    setattr(message, field, "synthetic tampered payload")
    db_session.commit()
    email.send_email_message.run(*checkpoint(message))
    assert email_outbox == [] and message.status == "failed"


def test_telegram_claim_returns_exact_approved_text_then_duplicate_claim_cannot_send(
    db_session, account, draft, runtime
):
    delivery = approve_telegram(db_session, account, draft)
    event = db_session.get_one(IntegrationEvent, delivery.integration_event_id)
    assert event.event_type == "report.approved"
    assert event.payload == {"report_id": str(draft.id), "revision": 1}
    runtime[0](db_session, draft.id)
    assert runtime[1] == ["dispatch"]
    first = report_delivery.claim(db_session, account, draft.id, claim_body(delivery))
    assert first.send and not first.delivered
    assert first.message == report_delivery.report_message(draft)
    assert REVIEWED_TEXT in first.message and "CV mới: 5" in first.message
    again = report_delivery.claim(db_session, account, draft.id, claim_body(delivery))
    assert not again.send and not again.delivered and again.message is None
    db_session.refresh(delivery)
    assert delivery.status == "sending" and delivery.sent_at is None


def test_telegram_sent_receipt_is_stored_and_replays_are_idempotent(db_session, account, draft):
    delivery = approve_telegram(db_session, account, draft)
    report_delivery.claim(db_session, account, draft.id, claim_body(delivery))
    receipt = report_delivery.ReportReceipt(
        **claim_body(delivery).model_dump(), outcome="sent", telegram_message_id=42
    )
    assert report_delivery.receipt(db_session, account, draft.id, receipt)
    db_session.refresh(delivery)
    first_sent_at = delivery.sent_at
    assert delivery.status == "sent" and first_sent_at is not None
    assert delivery.telegram_message_id == 42 and delivery.last_error_code is None
    assert report_delivery.receipt(db_session, account, draft.id, receipt)
    assert delivery.sent_at == first_sent_at
    assert not report_delivery.receipt(
        db_session, account, draft.id, receipt.model_copy(update={"telegram_message_id": 43})
    )
    claimed = report_delivery.claim(db_session, account, draft.id, claim_body(delivery))
    assert not claimed.send and claimed.delivered and claimed.message is None
    assert (
        db_session.scalar(
            select(func.count())
            .select_from(AuditLog)
            .where(AuditLog.action == "report.telegram_receipt")
        )
        == 1
    )


def test_receipt_requires_success_message_id_and_a_prior_claim(db_session, account, draft):
    delivery = approve_telegram(db_session, account, draft)
    receipt = report_delivery.ReportReceipt(
        **claim_body(delivery).model_dump(), outcome="sent", telegram_message_id=42
    )
    assert not report_delivery.receipt(db_session, account, draft.id, receipt)
    report_delivery.claim(db_session, account, draft.id, claim_body(delivery))
    with pytest.raises(AppError) as caught:
        report_delivery.receipt(
            db_session, account, draft.id, receipt.model_copy(update={"telegram_message_id": None})
        )
    assert caught.value.code == "REPORT_RECEIPT_INVALID"


@pytest.mark.parametrize(
    "change", ["missing_event", "revision", "payload", "type", "endpoint", "approver"]
)
@pytest.mark.parametrize("operation", ["claim", "receipt"])
def test_forged_or_stale_telegram_claims_do_not_expose_text(
    db_session, account, recipient, draft, change, operation
):
    delivery = approve_telegram(db_session, account, draft)
    body = claim_body(delivery)
    event = db_session.get_one(IntegrationEvent, delivery.integration_event_id)
    if change == "missing_event":
        body.delivery_id = uuid4()
    elif change == "revision":
        body.revision = 2
    elif change == "payload":
        event.payload = {"report_id": str(uuid4()), "revision": 1}
    elif change == "type":
        event.event_type = "report.daily_ready"
    elif change == "endpoint":
        db_session.get_one(WebhookEndpoint, event.endpoint_id).enabled = False
    else:
        account.role = UserRole.recruiter
    db_session.commit()
    with pytest.raises(AppError) as caught:
        if operation == "claim":
            report_delivery.claim(db_session, recipient, draft.id, body)
        else:
            report_delivery.receipt(
                db_session,
                recipient,
                draft.id,
                report_delivery.ReportReceipt(
                    **body.model_dump(), outcome="sent", telegram_message_id=42
                ),
            )
    assert caught.value.code in {"REPORT_DELIVERY_INVALID", "REPORT_FORBIDDEN"}
    assert REVIEWED_TEXT not in str(caught.value) and delivery.status == "queued"


def test_known_failed_telegram_retry_creates_new_event_and_invalidates_old_claim(
    db_session, account, draft
):
    delivery = approve_telegram(db_session, account, draft)
    old_body = claim_body(delivery)
    report_delivery.claim(db_session, account, draft.id, old_body)
    assert report_delivery.receipt(
        db_session,
        account,
        draft.id,
        report_delivery.ReportReceipt(**old_body.model_dump(), outcome="failed"),
    )
    assert delivery.status == "failed"
    report_delivery.retry_delivery(db_session, account, draft, delivery.id)
    db_session.commit()
    assert delivery.status == "queued" and delivery.integration_event_id != old_body.delivery_id
    old_event = db_session.get_one(IntegrationEvent, old_body.delivery_id)
    assert old_event.failed_at is not None
    with pytest.raises(AppError):
        report_delivery.claim(db_session, account, draft.id, old_body)
    claimed = report_delivery.claim(db_session, account, draft.id, claim_body(delivery))
    assert claimed.send and claimed.message == report_delivery.report_message(draft)


@pytest.mark.parametrize("state", ["sending", "uncertain", "sent", "queued"])
def test_retry_is_blocked_when_safety_of_another_send_is_unknown(db_session, account, draft, state):
    delivery = approve_telegram(db_session, account, draft)
    if state != "queued":
        report_delivery.claim(db_session, account, draft.id, claim_body(delivery))
    if state in {"uncertain", "sent"}:
        report_delivery.receipt(
            db_session,
            account,
            draft.id,
            report_delivery.ReportReceipt(
                **claim_body(delivery).model_dump(),
                outcome=state,
                telegram_message_id=42 if state == "sent" else None,
            ),
        )
    event_id = delivery.integration_event_id
    with pytest.raises(AppError) as caught:
        report_delivery.retry_delivery(db_session, account, draft, delivery.id)
    assert caught.value.code == "REPORT_RETRY_UNSAFE"
    assert delivery.integration_event_id == event_id and delivery.status == state


def test_known_failed_email_retry_keeps_frozen_payload_and_recipient(
    db_session, account, recipient, draft, runtime, email_outbox, monkeypatch
):
    delivery = approve_email(db_session, account, draft, recipient)
    message = db_session.get_one(EmailMessage, delivery.email_message_id)
    frozen = (message.id, message.message_id, message.subject, message.body_html, message.to_email)
    original = email.deliver
    monkeypatch.setattr(email, "deliver", MockFailure())
    email.send_email_message.run(*checkpoint(message), 3)
    db_session.refresh(delivery)
    assert message.status == "failed" and delivery.status == "failed"
    assert message.scheduled_for is None and email_outbox == []
    report_delivery.retry_delivery(db_session, account, draft, delivery.id)
    db_session.commit()
    assert delivery.status == "queued" and message.status == "queued"
    assert (
        message.id,
        message.message_id,
        message.subject,
        message.body_html,
        message.to_email,
    ) == frozen
    monkeypatch.setattr(email, "deliver", original)
    runtime[0](db_session, draft.id)
    assert len(email_outbox) == 1
    db_session.refresh(delivery)
    assert delivery.status == "sent"


class MockFailure:
    def __call__(self, *args, **kwargs):
        raise RuntimeError("synthetic private SMTP failure")


def test_legacy_queued_report_without_approval_is_blocked(
    db_session, account, runtime, email_outbox
):
    from app.reports.scheduled import report_id, report_kind, report_marker

    identifier = report_id(account.id, "daily", date(2026, 12, 9))
    row = EmailMessage(
        id=identifier,
        created_by=account.id,
        to_email=account.email,
        subject="Báo cáo tuyển dụng ngày giả",
        body_html="<p>Bản báo cáo cũ chưa duyệt.</p>",
        message_id=report_marker(identifier, "daily"),
        created_at=NOW,
        status="queued",
        scheduled_for=NOW,
    )
    db_session.add(row)
    db_session.commit()
    assert report_kind(row) == "daily"
    email.send_email_message.run(*checkpoint(row))
    assert row.status == "failed" and row.scheduled_for is None and email_outbox == []


def test_claim_receipt_api_requires_deliver_scope_and_current_manager(
    client, db_session, account, draft
):
    delivery = approve_telegram(db_session, account, draft)
    body = {"delivery_id": str(delivery.integration_event_id), "revision": 1}
    claim_url = f"/api/v1/integrations/reports/{draft.id}/claim"
    receipt_url = f"/api/v1/integrations/reports/{draft.id}/receipt"
    assert client.post(claim_url, json=body).status_code == 401
    _, summary_token = issue_token(
        db_session, account.id, ["reports:summary"], datetime.now(UTC) + timedelta(days=1)
    )
    _, deliver_token = issue_token(
        db_session, account.id, ["reports:deliver"], datetime.now(UTC) + timedelta(days=1)
    )
    db_session.commit()
    assert (
        client.post(
            claim_url, json=body, headers={"Authorization": "Bearer " + summary_token}
        ).status_code
        == 403
    )
    headers = {"Authorization": "Bearer " + deliver_token}
    claim = client.post(claim_url, json=body, headers=headers)
    assert claim.status_code == 200 and claim.json()["send"] is True
    assert claim.headers["cache-control"] == "no-store"
    assert claim.json()["message"] == report_delivery.report_message(draft)
    result = client.post(
        receipt_url,
        json={**body, "outcome": "sent", "telegram_message_id": 42},
        headers=headers,
    )
    assert result.status_code == 200 and result.json() == {"applied": True}
    account.role = UserRole.recruiter
    db_session.commit()
    assert client.post(claim_url, json=body, headers=headers).status_code == 403


@pytest.fixture
def isolated_telegram(empty_engine, monkeypatch):
    from alembic import command
    from sqlalchemy.orm import Session

    from tests.conftest import migration_config

    with empty_engine.begin() as connection:
        config = migration_config()
        config.attributes["connection"] = connection
        command.upgrade(config, "head")
    settings = Settings(
        _env_file=None,
        integration_webhooks_enabled=True,
        integration_webhook_origin="http://127.0.0.1:5678",
        integration_webhook_secret="synthetic-concurrent-report-key-32-chars",
    )
    monkeypatch.setattr(report_delivery, "get_settings", lambda: settings)
    monkeypatch.setattr(report_delivery, "dispatch_deliveries", lambda *args: None)
    with Session(empty_engine) as session:
        actor = User(
            email="concurrent-report@example.invalid",
            full_name="Quản lý đồng thời giả",
            password_hash="synthetic-unused-hash",
            role=UserRole.admin,
        )
        session.add(actor)
        session.flush()
        row = ReportDraft(
            kind="daily",
            from_date=date(2026, 12, 9),
            to_date=date(2026, 12, 10),
            as_of=NOW,
            snapshot=SNAPSHOT.copy(),
            status="ready",
            text=REVIEWED_TEXT,
            created_by=actor.id,
        )
        session.add(row)
        session.commit()
        delivery = approve_telegram(session, actor, row)
        actor_id, report_id, body = actor.id, row.id, claim_body(delivery)
        expected = report_delivery.report_message(row)
    return empty_engine, actor_id, report_id, body, settings, expected


def test_concurrent_telegram_claims_authorize_one_sender(isolated_telegram):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    from sqlalchemy.orm import Session

    empty_engine, actor_id, report_id, body, _, expected = isolated_telegram
    barrier = Barrier(2)

    def run():
        with Session(empty_engine) as session:
            actor = session.get_one(User, actor_id)
            barrier.wait(timeout=10)
            return report_delivery.claim(session, actor, report_id, body)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: run(), range(2)))
    assert sorted(result.send for result in results) == [False, True]
    assert [result.message for result in results if result.send] == [expected]
    assert all(result.message is None for result in results if not result.send)
    with Session(empty_engine) as session:
        assert session.scalars(select(ReportDelivery)).one().status == "sending"
        assert (
            session.scalar(
                select(func.count())
                .select_from(AuditLog)
                .where(AuditLog.action == "report.telegram_claimed")
            )
            == 1
        )


def wait_for_database_lock(engine, pid, future):
    """Wait for an observable DB lock or completion, without timing the race."""
    from threading import Event
    from time import monotonic

    from sqlalchemy import text

    deadline = monotonic() + 10
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as observer:
        while monotonic() < deadline:
            if future.done():
                return
            wait = observer.scalar(
                text("SELECT wait_event_type FROM pg_stat_activity WHERE pid = :pid"),
                {"pid": pid},
            )
            if wait == "Lock":
                return
            Event().wait(0.01)
    pytest.fail("Concurrent report operation neither reached its lock nor completed")


def test_webhook_timeout_never_overwrites_an_accepted_concurrent_sent_receipt(
    isolated_telegram, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from sqlalchemy import event
    from sqlalchemy.orm import Session

    engine, actor_id, report_id, body, settings, _ = isolated_telegram
    with Session(engine) as session:
        report_delivery.claim(session, session.get_one(User, actor_id), report_id, body)

    receipt_pid, receipt_started = [], Event()

    def send_receipt():
        with Session(engine) as session:
            receipt_pid.append(session.scalar(select(func.pg_backend_pid())))
            receipt_started.set()
            return report_delivery.receipt(
                session,
                session.get_one(User, actor_id),
                report_id,
                report_delivery.ReportReceipt(
                    **body.model_dump(), outcome="sent", telegram_message_id=42
                ),
            )

    monkeypatch.setattr(integration_webhooks, "send_event", lambda *args: "retry")
    receipt_future = None
    with ThreadPoolExecutor(max_workers=1) as pool:

        def after_status_read(connection, cursor, statement, parameters, context, executemany):
            nonlocal receipt_future
            if (
                context.execution_options.get("report_race_worker")
                and "FROM report_deliveries" in statement
                and receipt_future is None
            ):
                # Complete/attempt a real receipt after the worker's status SELECT
                # but before it decides whether a timeout means uncertain.
                receipt_future = pool.submit(send_receipt)
                assert receipt_started.wait(10)
                wait_for_database_lock(engine, receipt_pid[0], receipt_future)

        event.listen(engine, "after_cursor_execute", after_status_read)
        try:
            with Session(engine) as session:
                session.connection(execution_options={"report_race_worker": True})
                assert integration_webhooks.deliver_next(
                    session, settings, datetime.now(UTC) + timedelta(seconds=1)
                )
            assert receipt_future is not None
            accepted = receipt_future.result(timeout=10)
        finally:
            event.remove(engine, "after_cursor_execute", after_status_read)
    with Session(engine) as session:
        delivery = session.scalars(select(ReportDelivery)).one()
        # If receipt commits first, sent must survive. If the timeout holds the
        # row first, it may conservatively refuse the late receipt as uncertain.
        assert delivery.status == ("sent" if accepted else "uncertain")
        if accepted:
            assert delivery.telegram_message_id == 42 and delivery.sent_at is not None


def test_manual_retry_and_returning_webhook_share_event_then_delivery_lock_order(
    isolated_telegram, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    from sqlalchemy.orm import Session

    engine, actor_id, report_id, body, settings, _ = isolated_telegram
    with Session(engine) as session:
        report_delivery.claim(session, session.get_one(User, actor_id), report_id, body)
    retry_pid, retry_started = [], Event()

    def retry():
        with Session(engine) as session:
            retry_pid.append(session.scalar(select(func.pg_backend_pid())))
            retry_started.set()
            delivery = session.scalars(select(ReportDelivery)).one()
            return report_approvals.retry(
                session, session.get_one(User, actor_id), report_id, delivery.id
            )

    retry_future = None
    with ThreadPoolExecutor(max_workers=1) as pool:

        def failed_webhook(*args):
            nonlocal retry_future
            # The authenticated node has just recorded a definite rejection;
            # the outer worker still holds its outbox event until HTTP returns.
            with Session(engine) as receipt_session:
                assert report_delivery.receipt(
                    receipt_session,
                    receipt_session.get_one(User, actor_id),
                    report_id,
                    report_delivery.ReportReceipt(**body.model_dump(), outcome="failed"),
                )
            retry_future = pool.submit(retry)
            assert retry_started.wait(10)
            wait_for_database_lock(engine, retry_pid[0], retry_future)
            return False

        monkeypatch.setattr(integration_webhooks, "send_event", failed_webhook)
        with Session(engine) as session:
            assert integration_webhooks.deliver_next(
                session, settings, datetime.now(UTC) + timedelta(seconds=1)
            )
        assert retry_future is not None
        retry_future.result(timeout=10)
    with Session(engine) as session:
        delivery = session.scalars(select(ReportDelivery)).one()
        assert delivery.status == "queued" and delivery.integration_event_id != body.delivery_id
        assert session.get_one(IntegrationEvent, body.delivery_id).failed_at is not None


@pytest.mark.parametrize("recover_by", ["approved_replay", "periodic_worker"])
def test_committed_approval_recovers_a_crash_before_publish_and_smtp_sends_once(
    isolated_telegram, monkeypatch, email_outbox, recover_by
):
    from sqlalchemy.orm import Session

    engine, actor_id, _, _, _, _ = isolated_telegram

    @contextmanager
    def worker_session():
        with Session(engine) as session:
            yield session

    for module in (email, reports):
        monkeypatch.setattr(module, "worker_session", worker_session)

    def crash_before_publish(*args):
        raise RuntimeError("synthetic producer interrupted after commit")

    with Session(engine) as session:
        row = ReportDraft(
            kind="daily",
            from_date=date(2026, 12, 8),
            to_date=date(2026, 12, 9),
            as_of=NOW,
            snapshot=SNAPSHOT.copy(),
            status="ready",
            text=REVIEWED_TEXT,
            created_by=actor_id,
        )
        session.add(row)
        session.commit()
        identifier = row.id
        body = ApproveReport(expected_revision=1, email_recipient_ids=[actor_id])
        with monkeypatch.context() as patch:
            patch.setattr(report_delivery, "dispatch_deliveries", crash_before_publish)
            with pytest.raises(RuntimeError, match="synthetic producer interrupted"):
                report_approvals.approve(session, session.get_one(User, actor_id), identifier, body)
    with Session(engine) as observer:
        row = observer.get_one(ReportDraft, identifier)
        assert row.status == "approved" and row.approved_revision == 1
        delivery = observer.scalars(
            select(ReportDelivery).where(ReportDelivery.report_id == identifier)
        ).one()
        message = observer.get_one(EmailMessage, delivery.email_message_id)
        frozen = message.id, message.message_id, message.body_html
        assert delivery.status == message.status == "queued" and email_outbox == []
    monkeypatch.setattr(report_delivery, "dispatch_deliveries", dispatch_report_deliveries)
    if recover_by == "periodic_worker":
        assert reports.recover_report_deliveries.run() == 1
    else:
        with Session(engine) as session:
            report_approvals.approve(session, session.get_one(User, actor_id), identifier, body)
    assert len(email_outbox) == 1
    assert reports.recover_report_deliveries.run() == 0
    with Session(engine) as session:
        # An ordinary duplicate approval is also harmless after delivery.
        report_approvals.approve(session, session.get_one(User, actor_id), identifier, body)
        delivery = session.scalars(
            select(ReportDelivery).where(ReportDelivery.report_id == identifier)
        ).one()
        message = session.get_one(EmailMessage, delivery.email_message_id)
        assert (message.id, message.message_id, message.body_html) == frozen
        assert message.status == delivery.status == "sent" and delivery.sent_at is not None
        assert session.scalar(select(func.count()).select_from(EmailMessage)) == 1
        assert (
            session.scalar(
                select(func.count())
                .select_from(ReportDelivery)
                .where(ReportDelivery.channel == "email")
            )
            == 1
        )
    assert len(email_outbox) == 1


def test_periodic_recovery_is_bounded_distinct_and_excludes_unapproved_and_other_states(
    isolated_telegram, monkeypatch
):
    from sqlalchemy.orm import Session

    engine, actor_id, _, _, _, _ = isolated_telegram
    queued_ids = []
    with Session(engine) as session:
        actor = session.get_one(User, actor_id)
        extra = User(
            email="recovery-extra@example.invalid",
            full_name="Quản lý phục hồi giả",
            password_hash="synthetic-unused-hash",
            role=UserRole.lead,
        )
        session.add(extra)
        session.commit()
        for index, status in enumerate(
            ["queued"] * 11 + ["sending", "failed", "uncertain", "sent"]
        ):
            day = date(2026, 11, 1) + timedelta(days=index)
            row = ReportDraft(
                kind="daily",
                from_date=day,
                to_date=day + timedelta(days=1),
                as_of=NOW,
                snapshot=SNAPSHOT.copy(),
                status="ready",
                text=REVIEWED_TEXT,
                created_by=actor_id,
                created_at=NOW + timedelta(seconds=index),
            )
            session.add(row)
            session.commit()
            report_approvals.approve(
                session,
                actor,
                row.id,
                ApproveReport(
                    expected_revision=1,
                    email_recipient_ids=[actor_id, extra.id] if index == 0 else [actor_id],
                ),
            )
            for delivery in session.scalars(
                select(ReportDelivery).where(ReportDelivery.report_id == row.id)
            ):
                delivery.status = status
            session.commit()
            if status == "queued":
                queued_ids.append(row.id)
        unapproved = ReportDraft(
            kind="daily",
            from_date=date(2026, 11, 30),
            to_date=date(2026, 12, 1),
            as_of=NOW,
            snapshot=SNAPSHOT.copy(),
            status="ready",
            text=REVIEWED_TEXT,
            created_by=actor_id,
            created_at=NOW - timedelta(days=1),
        )
        session.add(unapproved)
        session.flush()
        session.add(
            ReportDelivery(
                report_id=unapproved.id, channel="email", recipient_id=actor_id, status="queued"
            )
        )
        session.commit()

    @contextmanager
    def worker_session():
        with Session(engine) as session:
            yield session

    dispatched = []
    monkeypatch.setattr(reports, "worker_session", worker_session)
    monkeypatch.setattr(
        report_delivery,
        "dispatch_deliveries",
        lambda session, identifier: dispatched.append(identifier),
    )
    assert reports.recover_report_deliveries.run() == 10
    assert dispatched == queued_ids[:10] and len(set(dispatched)) == 10
