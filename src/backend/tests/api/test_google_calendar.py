"""T41: real PostgreSQL, synthetic interview data, no external requests."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models import AuditLog, IntegrationEvent, Interview, WebhookEndpoint
from app.models.enums import ApplicationStage
from app.services.integration_events import PATHS
from app.services.privacy import freeze_candidate
from tests.api.test_integration_tokens import service_headers
from tests.api.test_pipeline import seed_records
from tests.api.test_recruitment import INTERVIEW
from tests.auth_helpers import csrf_headers, sign_in


@pytest.fixture
def setup_calendar(db_session, account, monkeypatch):
    monkeypatch.setattr(get_settings(), "integration_webhooks_enabled", True)
    data = seed_records(db_session, account)
    data.application.stage = ApplicationStage.submitted
    db_session.add(WebhookEndpoint(id=uuid4(), path=PATHS["calendar"], enabled=True))
    db_session.commit()
    return data


def create_interview(client, data):
    sign_in(client)
    response = client.post(
        f"/api/v1/applications/{data.application.id}/interviews",
        json=INTERVIEW,
        headers=csrf_headers(client),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def events(session):
    return list(
        session.scalars(
            select(IntegrationEvent)
            .where(IntegrationEvent.event_type == "interview.calendar_changed")
            .order_by(IntegrationEvent.created_at, IntegrationEvent.id)
        )
    )


def test_create_reschedule_cancel_and_private_projection(
    client, db_session, account, setup_calendar, email_outbox
):
    interview_id = create_interview(client, setup_calendar)
    _, headers = service_headers(db_session, account, ["calendar:sync"])
    path = f"/api/v1/integrations/calendar/interviews/{interview_id}"
    first = client.get(path, headers=headers)
    assert first.status_code == 200, first.text
    assert first.headers["cache-control"] == "no-store"
    data = first.json()
    assert data["google_event_id"] == "ats" + UUID(interview_id).hex
    assert data["revision"] == 1 and not data["cancelled"]
    assert datetime.fromisoformat(data["start"].replace("Z", "+00:00")) == datetime(
        2026, 11, 10, 2, 30, tzinfo=UTC
    )
    assert all(
        marker not in first.text
        for marker in ("Ứng viên giả", "Địa điểm giả", "Người phỏng vấn giả", "@example.invalid")
    )
    changed = client.patch(
        f"/api/v1/interviews/{interview_id}",
        json={
            "scheduled_at": "2026-11-11T10:00:00+07:00",
            "duration_minutes": 90,
        },
        headers=csrf_headers(client),
    )
    assert changed.status_code == 200 and changed.json()["calendar_revision"] == 2
    # A feedback edit does not create a redundant calendar delivery.
    assert (
        client.patch(
            f"/api/v1/interviews/{interview_id}",
            json={"feedback": "Nhận xét giả"},
            headers=csrf_headers(client),
        ).status_code
        == 200
    )
    assert len(events(db_session)) == 2
    assert (
        client.post(
            f"/api/v1/interviews/{interview_id}/cancel", headers=csrf_headers(client)
        ).status_code
        == 204
    )
    cancelled = client.get(path, headers=headers).json()
    assert cancelled["cancelled"] and cancelled["revision"] == 3
    assert all(set(event.payload) == {"interview_id", "revision"} for event in events(db_session))
    db_session.refresh(setup_calendar.application)
    assert setup_calendar.application.stage == ApplicationStage.interview
    assert not email_outbox


@pytest.mark.parametrize("transport_failure", [False, True])
def test_receipts_replay_stale_delivery_and_retry(
    client, db_session, account, setup_calendar, transport_failure
):
    interview_id = create_interview(client, setup_calendar)
    _, headers = service_headers(db_session, account, ["calendar:sync"])
    service = f"/api/v1/integrations/calendar/interviews/{interview_id}/receipt"
    view = f"/api/v1/interviews/{interview_id}/calendar"
    delivery = events(db_session)[0]
    receipt = {
        "delivery_id": str(delivery.id),
        "revision": 1,
        "google_event_id": "ats" + UUID(interview_id).hex,
        "meeting_url": "https://meet.google.com/aaa-bbbb-ccc",
    }
    assert client.get(view).json()["status"] == "pending"
    # Repeated clicks while pending cannot generate duplicate outbox entries.
    assert client.post(view + "/retry", headers=csrf_headers(client)).status_code == 200
    assert len(events(db_session)) == 1
    for _ in range(2):
        response = client.post(service, json=receipt, headers=headers)
        assert response.status_code == 200 and response.json() == {"applied": True}
    assert client.get(view).json()["status"] == "synced"
    audits = list(
        db_session.scalars(
            select(AuditLog).where(
                AuditLog.entity_id == UUID(interview_id),
                AuditLog.action == "interview.calendar_synced",
            )
        )
    )
    assert len(audits) == 1 and all("meet.google" not in str(a.details) for a in audits)
    assert (
        client.patch(
            f"/api/v1/interviews/{interview_id}",
            json={"duration_minutes": 100},
            headers=csrf_headers(client),
        ).status_code
        == 200
    )
    stale = client.post(service, json=receipt, headers=headers)
    assert stale.status_code == 200 and stale.json() == {"applied": False}
    assert client.get(view).json()["status"] == "pending"
    latest = events(db_session)[-1]
    if transport_failure:
        latest.attempts = 1  # An HTTP 5xx is retryable, but HR must see the failed attempt.
    else:
        latest.failed_at = datetime.now(UTC)
    db_session.commit()
    assert client.get(view).json()["status"] == "failed"
    retried = client.post(view + "/retry", headers=csrf_headers(client))
    assert retried.status_code == 200 and retried.json()["status"] == "pending"
    assert len(events(db_session)) == 3


@pytest.mark.parametrize("failure", ["missing", "wrong_scope", "revoked", "outsider", "inactive"])
def test_service_scope_and_current_job_access(client, db_session, account, setup_calendar, failure):
    interview_id = create_interview(client, setup_calendar)
    sponsor = setup_calendar.other if failure == "outsider" else account
    scope = "reports:summary" if failure == "wrong_scope" else "calendar:sync"
    token_id, headers = service_headers(db_session, sponsor, [scope])
    if failure == "missing":
        headers = {}
    if failure == "revoked":
        from app.services.integration_tokens import revoke_token

        revoke_token(db_session, token_id)
    if failure == "inactive":
        account.is_active = False
    db_session.commit()
    client.cookies.clear()
    response = client.get(
        f"/api/v1/integrations/calendar/interviews/{interview_id}", headers=headers
    )
    assert response.status_code in {401, 403}, response.text
    assert db_session.get_one(Interview, UUID(interview_id)).calendar_synced_revision == 0


@pytest.mark.parametrize(
    "replacement",
    [
        {"delivery_id": str(uuid4())},
        {"google_event_id": "ats" + "0" * 32},
        {"meeting_url": "https://example.invalid/not-meet"},
        {"meeting_url": "javascript:alert(1)"},
        {"stage": "hired"},
    ],
)
def test_receipt_cannot_change_other_objects_or_accept_arbitrary_links(
    client, db_session, account, setup_calendar, replacement
):
    interview_id = create_interview(client, setup_calendar)
    _, headers = service_headers(db_session, account, ["calendar:sync"])
    receipt = {
        "delivery_id": str(events(db_session)[0].id),
        "revision": 1,
        "google_event_id": "ats" + UUID(interview_id).hex,
        **replacement,
    }
    response = client.post(
        f"/api/v1/integrations/calendar/interviews/{interview_id}/receipt",
        json=receipt,
        headers=headers,
    )
    assert response.status_code in {409, 422}, response.text
    row = db_session.get_one(Interview, UUID(interview_id))
    assert row.calendar_synced_revision == 0 and row.calendar_meeting_url is None


def test_disabled_calendar_is_not_sent(client, db_session, account, setup_calendar, monkeypatch):
    monkeypatch.setattr(get_settings(), "integration_webhooks_enabled", False)
    interview_id = create_interview(client, setup_calendar)
    assert client.get(f"/api/v1/interviews/{interview_id}/calendar").json()["status"] == "disabled"
    assert (
        client.post(
            f"/api/v1/interviews/{interview_id}/calendar/retry", headers=csrf_headers(client)
        ).status_code
        == 409
    )


@pytest.mark.parametrize("paused", [False, True])
def test_erasure_clears_links_queues_cleanup_and_rejects_late_receipts(
    client, db_session, account, setup_calendar, paused
):
    interview_id = create_interview(client, setup_calendar)
    _, headers = service_headers(db_session, account, ["calendar:sync"])
    path = f"/api/v1/integrations/calendar/interviews/{interview_id}"
    view = f"/api/v1/interviews/{interview_id}/calendar"
    receipt = {
        "delivery_id": str(events(db_session)[0].id),
        "revision": 1,
        "google_event_id": "ats" + UUID(interview_id).hex,
        "meeting_url": "https://meet.google.com/aaa-bbbb-ccc",
    }
    assert client.post(path + "/receipt", json=receipt, headers=headers).json()["applied"]
    endpoint = db_session.scalar(
        select(WebhookEndpoint).where(WebhookEndpoint.path == PATHS["calendar"])
    )
    endpoint.enabled = not paused
    db_session.commit()
    freeze_candidate(db_session, setup_calendar.candidate.id, datetime.now(UTC))
    row = db_session.get_one(Interview, UUID(interview_id))
    assert row.calendar_meeting_url is None and row.calendar_revision == 2
    # Pausing delivery must not discard the obligation to delete an existing event.
    assert len(events(db_session)) == 2
    assert events(db_session)[-1].payload == {"interview_id": interview_id, "revision": 2}
    assert client.get(view).status_code == 404
    endpoint.enabled = True
    db_session.commit()
    snapshot = client.get(path, headers=headers).json()
    assert snapshot["cancelled"] and snapshot["revision"] == 2
    for revision in (1, 2):
        late = client.post(
            path + "/receipt", json={**receipt, "revision": revision}, headers=headers
        )
        assert late.status_code == 200 and late.json() == {"applied": False}
        db_session.refresh(row)
        assert row.calendar_meeting_url is None
    cancelled = {
        **receipt,
        "delivery_id": str(events(db_session)[-1].id),
        "revision": 2,
        "cancelled": True,
        "meeting_url": None,
    }
    for _ in range(2):
        assert client.post(path + "/receipt", json=cancelled, headers=headers).json()["applied"]
    # A repeated freeze cannot create unlimited deletion work.
    freeze_candidate(db_session, setup_calendar.candidate.id, datetime.now(UTC))
    assert len(events(db_session)) == 2
    db_session.refresh(row)
    assert row.calendar_synced_revision == 2 and row.calendar_meeting_url is None
    db_session.refresh(setup_calendar.application)
    assert setup_calendar.application.stage == ApplicationStage.interview
