"""T43: manual Job publishing (W7) on PostgreSQL with synthetic data and zero network calls."""

from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.models import AuditLog, IntegrationEvent, WebhookEndpoint
from app.models.enums import JobStatus
from app.models.users import UserRole
from app.services.integration_events import PATHS
from app.workers.integration_webhooks import deliver_integration_webhooks
from tests.api.test_integration_tokens import service_headers
from tests.api.test_pipeline import seed_records
from tests.auth_helpers import csrf_headers, sign_in


@pytest.fixture
def pub_env(db_session, account, monkeypatch):
    account.role = UserRole.lead
    db_session.flush()
    data = seed_records(db_session, account)
    data.job.status = JobStatus.open
    data.job.salary_min = 25_000_000
    data.job.salary_max = 40_000_000
    monkeypatch.setattr(deliver_integration_webhooks, "delay", Mock())
    db_session.commit()
    return data


def _enable_publishing(db_session, monkeypatch):
    monkeypatch.setattr(get_settings(), "integration_webhooks_enabled", True)
    db_session.add(WebhookEndpoint(id=uuid4(), path=PATHS["job-publishing"], enabled=True))
    db_session.commit()


def _pub_events(db_session):
    return list(
        db_session.scalars(
            select(IntegrationEvent)
            .where(IntegrationEvent.event_type == "job.publication_changed")
            .order_by(IntegrationEvent.created_at.asc(), IntegrationEvent.id.asc())
        )
    )


def test_disabled_by_default_and_blocks_publish(client, db_session, pub_env):
    sign_in(client)
    listed = client.get(f"/api/v1/jobs/{pub_env.job.id}/publications")
    assert listed.status_code == 200
    body = listed.json()
    assert body["enabled"] is False
    assert [item["channel"] for item in body["items"]] == ["webhook", "linkedin", "facebook"]
    assert all(item["status"] == "not_published" for item in body["items"])

    resp = client.post(
        f"/api/v1/jobs/{pub_env.job.id}/publications/webhook/publish",
        headers=csrf_headers(client),
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "INTEGRATION_DISABLED"
    assert _pub_events(db_session) == []


def test_recruiter_owner_cannot_publish_or_sponsor_publish_token(
    client, db_session, account, pub_env, monkeypatch
):
    _enable_publishing(db_session, monkeypatch)
    account.role = UserRole.recruiter
    pub_env.job.owner_id = account.id
    db_session.commit()

    sign_in(client)
    assert client.get(f"/api/v1/jobs/{pub_env.job.id}/publications").status_code == 403
    assert (
        client.post(
            f"/api/v1/jobs/{pub_env.job.id}/publications/linkedin/publish",
            headers=csrf_headers(client),
        ).status_code
        == 403
    )

    _, headers = service_headers(db_session, account, ["jobs:publish"])
    assert (
        client.get(
            f"/api/v1/integrations/publications/{pub_env.job.id}/linkedin", headers=headers
        ).status_code
        == 403
    )


def test_publish_requires_open_job_and_unpublish_requires_prior_publish(
    client, db_session, pub_env, monkeypatch
):
    _enable_publishing(db_session, monkeypatch)
    sign_in(client)
    headers = csrf_headers(client)

    unpub = client.post(
        f"/api/v1/jobs/{pub_env.job.id}/publications/facebook/unpublish", headers=headers
    )
    assert unpub.status_code == 409
    assert unpub.json()["error"]["code"] == "NOT_PUBLISHED"

    for status in (JobStatus.draft, JobStatus.on_hold, JobStatus.closed):
        pub_env.job.status = status
        db_session.commit()
        res = client.post(
            f"/api/v1/jobs/{pub_env.job.id}/publications/facebook/publish", headers=headers
        )
        assert res.status_code == 409
        assert res.json()["error"]["code"] == "JOB_NOT_OPEN"


def test_full_publish_receipt_validation_and_unpublish_after_close(
    client, db_session, account, pub_env, monkeypatch
):
    _enable_publishing(db_session, monkeypatch)
    sign_in(client)
    headers = csrf_headers(client)
    job_id = pub_env.job.id

    published = client.post(f"/api/v1/jobs/{job_id}/publications/linkedin/publish", headers=headers)
    assert published.status_code == 200
    assert published.json()["status"] == "pending"
    assert published.json()["action"] == "publish"
    assert published.json()["revision"] == 1

    evts = _pub_events(db_session)
    assert len(evts) == 1
    assert evts[0].payload == {"job_id": str(job_id), "channel": "linkedin", "revision": 1}

    # Wrong service scope rejected.
    _, wrong_headers = service_headers(db_session, account, ["reports:summary"])
    assert (
        client.get(
            f"/api/v1/integrations/publications/{job_id}/linkedin", headers=wrong_headers
        ).status_code
        == 403
    )

    _, svc_headers = service_headers(db_session, account, ["jobs:publish"])
    snap_res = client.get(
        f"/api/v1/integrations/publications/{job_id}/linkedin", headers=svc_headers
    )
    assert snap_res.status_code == 200
    assert snap_res.headers["cache-control"] == "no-store"
    snap = snap_res.json()
    assert snap["job_id"] == str(job_id)
    assert snap["channel"] == "linkedin"
    assert snap["revision"] == 1
    assert snap["action"] == "publish"
    # No salary or internal contacts leaked.
    for forbidden in ("salary_min", "salary_max", "owner_id", "owner_email", "contact_email"):
        assert forbidden not in snap

    # Unsafe external URLs rejected at schema validation (422).
    for bad_url in (
        "javascript:alert(1)",
        "http://boards.example.invalid/1",
        "https://127.0.0.1/internal",
        "https://127.0.0.1\\.example.invalid/1",
        "https://localhost\\.example.invalid/1",
        "https://sub.localhost/1",
        "https://0177.0.0.1/1",
        "https://0x7f.0.0.1/1",
        "https://127.1/1",
        "https://boards.example.invalid:0/1",
        "https://boards.example.invalid:99999/1",
        "https://user:pass@boards.example.invalid/1",
        "https://intranet.local/1",
    ):
        bad = client.post(
            f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
            json={
                "delivery_id": str(evts[0].id),
                "revision": 1,
                "status": "published",
                "external_url": bad_url,
            },
            headers=svc_headers,
        )
        assert bad.status_code == 422, bad_url

    # Action/status mismatch and wrong delivery/channel rejected (409).
    mismatch = client.post(
        f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
        json={"delivery_id": str(evts[0].id), "revision": 1, "status": "unpublished"},
        headers=svc_headers,
    )
    assert mismatch.status_code == 409
    wrong_delivery = client.post(
        f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
        json={"delivery_id": str(uuid4()), "revision": 1, "status": "published"},
        headers=svc_headers,
    )
    assert wrong_delivery.status_code == 409

    # Valid receipt + idempotent replay.
    ok_payload = {
        "delivery_id": str(evts[0].id),
        "revision": 1,
        "status": "published",
        "external_id": "li-999",
        "external_url": "https://www.linkedin.example.invalid/jobs/999",
    }
    first = client.post(
        f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
        json=ok_payload,
        headers=svc_headers,
    )
    assert first.status_code == 200
    assert first.json() == {"applied": True}
    replay = client.post(
        f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
        json=ok_payload,
        headers=svc_headers,
    )
    assert replay.status_code == 200
    assert replay.json() == {"applied": True}

    conflict = client.post(
        f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
        json={"delivery_id": str(evts[0].id), "revision": 1, "status": "failed"},
        headers=svc_headers,
    )
    assert conflict.status_code == 409

    # Close the job — unpublish MUST still be allowed so HR can take down the post.
    pub_env.job.status = JobStatus.closed
    db_session.commit()
    unpub = client.post(f"/api/v1/jobs/{job_id}/publications/linkedin/unpublish", headers=headers)
    assert unpub.status_code == 200
    assert unpub.json()["revision"] == 2
    assert unpub.json()["action"] == "unpublish"

    # Stale receipt for revision 1 is safely ignored.
    stale = client.post(
        f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
        json=ok_payload,
        headers=svc_headers,
    )
    assert stale.status_code == 200
    assert stale.json() == {"applied": False}

    # Unpublish snapshot works on closed job and receipt clears external_url.
    unpub_snap = client.get(
        f"/api/v1/integrations/publications/{job_id}/linkedin", headers=svc_headers
    )
    assert unpub_snap.status_code == 200
    assert unpub_snap.json()["action"] == "unpublish"
    assert unpub_snap.json()["external_id"] == "li-999"

    evts = _pub_events(db_session)
    assert len(evts) == 2
    done_unpub = client.post(
        f"/api/v1/integrations/publications/{job_id}/linkedin/receipt",
        json={"delivery_id": str(evts[1].id), "revision": 2, "status": "unpublished"},
        headers=svc_headers,
    )
    assert done_unpub.status_code == 200
    assert done_unpub.json() == {"applied": True}

    listed = client.get(f"/api/v1/jobs/{job_id}/publications").json()["items"]
    linkedin = next(item for item in listed if item["channel"] == "linkedin")
    assert linkedin["status"] == "unpublished"
    assert linkedin["external_url"] is None
    assert linkedin["external_id"] == "li-999"

    actions = [
        row.action
        for row in db_session.scalars(
            select(AuditLog)
            .where(AuditLog.entity == "job", AuditLog.entity_id == job_id)
            .order_by(AuditLog.created_at.asc())
        )
    ]
    assert actions == [
        "job.publish_requested",
        "job.publication_synced",
        "job.unpublish_requested",
        "job.publication_synced",
    ]


def test_admin_can_toggle_job_publishing_integration_setting(client, db_session, account):
    account.role = UserRole.admin
    db_session.commit()
    sign_in(client)
    res = client.put(
        "/api/v1/settings/integrations/job-publishing",
        json={"enabled": True},
        headers=csrf_headers(client),
    )
    assert res.status_code == 200
    assert res.json() == {"kind": "job-publishing", "enabled": True}
