"""T51: Zalo ZNS template management, consent + HR confirmation, worker, and T29 purge."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock
from uuid import UUID

import httpx
import pytest
from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import get_settings
from app.models import AuditLog, IntegrationSecret, ZaloMessage, ZaloTemplate
from app.models.users import UserRole
from app.services.privacy import freeze_candidate, purge_candidate
from app.storage import LocalStorage
from app.workers import zalo as zalo_worker
from app.zalo import client as zalo_client
from tests.api.test_pipeline import seed_records
from tests.auth_helpers import csrf_headers, sign_in


class _FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, tuple[str, int | None]] = {}

    def get(self, key: str) -> str | None:
        item = self.store.get(key)
        return item[0] if item else None

    def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.store[key] = (value, ex)


@pytest.fixture
def zalo_env(db_session, account, monkeypatch):
    account.role = UserRole.lead
    db_session.flush()
    data = seed_records(db_session, account)
    data.candidate.phone = "0900 000 123"
    data.candidate.consent_at = datetime.now(UTC) - timedelta(hours=1)
    tpl = ZaloTemplate(
        template_id="ZNS_300001",
        name="Mời phỏng vấn giả",
        purpose="interview_invite",
        param_keys=["candidate_name", "time_slot"],
        is_active=True,
    )
    db_session.add(tpl)
    dispatched = Mock()
    monkeypatch.setattr(zalo_worker.send_zalo_message, "apply_async", dispatched)
    db_session.commit()
    return data, tpl, dispatched


def test_normalize_vn_phone_and_zalo_client_seals_tokens():
    assert zalo_client.normalize_vn_phone("0900 123.456") == "84900123456"
    assert zalo_client.normalize_vn_phone("+84-900-123-456") == "84900123456"
    assert zalo_client.normalize_vn_phone("84900123456") == "84900123456"
    for invalid in ("", "0123", "84012345678", "+14155550100", "0900abc123", "849001234567"):
        assert zalo_client.normalize_vn_phone(invalid) is None

    settings = get_settings().model_copy(
        update={
            "secret_key": SecretStr("synthetic-signing-key-at-least-32-bytes-long"),
            "zalo_oa_app_id": "app-123",
            "zalo_oa_secret_key": SecretStr("SECRET_ZALO_APP"),
            "zalo_oa_refresh_token": SecretStr("INITIAL_REFRESH"),
        }
    )
    redis = _FakeRedis()
    urls: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        urls.append(str(req.url))
        if req.url == httpx.URL(zalo_client.ZALO_OAUTH_URL):
            return httpx.Response(
                200,
                json={
                    "access_token": "SECRET_ZALO_ACCESS",
                    "refresh_token": "ROTATED_REFRESH_TOKEN",
                    "expires_in": "90000",
                },
            )
        assert req.url == httpx.URL(zalo_client.ZALO_ZNS_URL)
        assert req.headers["access_token"] == "SECRET_ZALO_ACCESS"
        return httpx.Response(
            200, json={"error": 0, "message": "Success", "data": {"msg_id": "zm-9"}}
        )

    msg_id = zalo_client.send_template(
        settings,
        phone="0900000123",
        template_id="ZNS_300001",
        template_data={"candidate_name": "Ung vien gia"},
        tracking_id="trk-1",
        transport=httpx.MockTransport(handler),
        redis_client=redis,
    )
    assert msg_id == "zm-9"
    assert urls == [zalo_client.ZALO_OAUTH_URL, zalo_client.ZALO_ZNS_URL]
    raw_dump = repr(redis.store)
    assert "SECRET_ZALO_ACCESS" not in raw_dump
    assert "ROTATED_REFRESH_TOKEN" not in raw_dump

    # Error -124 (expired/invalid cached OA token) triggers one force_refresh retry.
    zns_calls = 0

    def retry_handler(req: httpx.Request) -> httpx.Response:
        nonlocal zns_calls
        if req.url == httpx.URL(zalo_client.ZALO_OAUTH_URL):
            return httpx.Response(
                200, json={"access_token": "FRESH_ZALO_ACCESS", "expires_in": 3600}
            )
        zns_calls += 1
        if zns_calls == 1:
            return httpx.Response(200, json={"error": -124, "message": "Invalid token"})
        assert req.headers["access_token"] == "FRESH_ZALO_ACCESS"
        return httpx.Response(200, json={"error": 0, "data": {"msg_id": "zm-10"}})

    retried_id = zalo_client.send_template(
        settings,
        phone="0900000123",
        template_id="ZNS_300001",
        template_data={"candidate_name": "Ung vien gia"},
        tracking_id="trk-2",
        transport=httpx.MockTransport(retry_handler),
        redis_client=redis,
    )
    assert retried_id == "zm-10"
    assert zns_calls == 2


def test_template_crud_rbac_and_duplicate_code(client, db_session, account):
    account.role = UserRole.recruiter
    db_session.commit()
    sign_in(client)
    assert (
        client.post(
            "/api/v1/zalo/templates",
            json={"template_id": "Z1", "name": "Mẫu 1", "purpose": "cv_received", "param_keys": []},
            headers=csrf_headers(client),
        ).status_code
        == 403
    )

    account.role = UserRole.lead
    db_session.commit()
    headers = csrf_headers(client)
    created = client.post(
        "/api/v1/zalo/templates",
        json={
            "template_id": "ZNS_OFFER_1",
            "name": "Thông báo đề nghị giả",
            "purpose": "offer_notice",
            "param_keys": ["candidate_name"],
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    row_id = created.json()["id"]

    dup = client.post(
        "/api/v1/zalo/templates",
        json={
            "template_id": "ZNS_OFFER_1",
            "name": "Trùng mã",
            "purpose": "offer_notice",
            "param_keys": [],
        },
        headers=headers,
    )
    assert dup.status_code == 409
    assert dup.json()["error"]["code"] == "ZALO_TEMPLATE_EXISTS"

    patched = client.patch(
        f"/api/v1/zalo/templates/{row_id}",
        json={"is_active": False},
        headers=headers,
    )
    assert patched.status_code == 200
    assert patched.json()["is_active"] is False


def test_draft_requires_consent_exact_params_and_valid_phone(client, db_session, zalo_env):
    data, tpl, dispatched = zalo_env
    sign_in(client)
    headers = csrf_headers(client)

    # Extra or missing param_keys rejected.
    extra = client.post(
        f"/api/v1/applications/{data.application.id}/zalo-messages",
        json={
            "template_id": str(tpl.id),
            "template_data": {"candidate_name": "A", "time_slot": "09:00", "extra": "x"},
        },
        headers=headers,
    )
    assert extra.status_code == 422

    bad_phone = client.post(
        f"/api/v1/applications/{data.application.id}/zalo-messages",
        json={
            "template_id": str(tpl.id),
            "to_phone": "12345",
            "template_data": {"candidate_name": "A", "time_slot": "09:00"},
        },
        headers=headers,
    )
    assert bad_phone.status_code == 422
    assert bad_phone.json()["error"]["code"] == "INVALID_PHONE"

    mismatch_phone = client.post(
        f"/api/v1/applications/{data.application.id}/zalo-messages",
        json={
            "template_id": str(tpl.id),
            "to_phone": "0911111999",
            "template_data": {"candidate_name": "A", "time_slot": "09:00"},
        },
        headers=headers,
    )
    assert mismatch_phone.status_code == 422
    assert mismatch_phone.json()["error"]["code"] == "PHONE_MISMATCH"

    data.candidate.consent_at = None
    db_session.commit()
    no_consent = client.post(
        f"/api/v1/applications/{data.application.id}/zalo-messages",
        json={
            "template_id": str(tpl.id),
            "template_data": {"candidate_name": "A", "time_slot": "09:00"},
        },
        headers=headers,
    )
    assert no_consent.status_code == 422
    assert no_consent.json()["error"]["code"] == "CONSENT_REQUIRED"
    dispatched.assert_not_called()


def test_confirm_send_gated_by_flag_worker_delivery_rate_cap_cancel_and_purge(
    client, db_session, account, zalo_env, tmp_path, monkeypatch
):
    data, tpl, dispatched = zalo_env
    sign_in(client)
    headers = csrf_headers(client)

    draft_res = client.post(
        f"/api/v1/applications/{data.application.id}/zalo-messages",
        json={
            "template_id": str(tpl.id),
            "template_data": {
                "candidate_name": "Ứng viên Giả Secret",
                "time_slot": "14:00 15/12/2026",
            },
        },
        headers=headers,
    )
    assert draft_res.status_code == 201, draft_res.text
    msg_id = UUID(draft_res.json()["id"])
    assert draft_res.json()["status"] == "draft"
    assert draft_res.json()["to_phone"] == "84900000123"
    dispatched.assert_not_called()

    # Disabled by default -> 409 INTEGRATION_DISABLED.
    blocked = client.post(f"/api/v1/zalo/messages/{msg_id}/send", headers=headers)
    assert blocked.status_code == 409
    assert blocked.json()["error"]["code"] == "INTEGRATION_DISABLED"

    # Enable flag and confirm send explicitly.
    monkeypatch.setattr(get_settings(), "zalo_zns_enabled", True)
    queued_res = client.post(f"/api/v1/zalo/messages/{msg_id}/send", headers=headers)
    assert queued_res.status_code == 202, queued_res.text
    assert queued_res.json()["status"] == "queued"
    assert dispatched.call_count == 1
    task_args = dispatched.call_args.kwargs["args"]
    # Task arguments contain IDs/timestamp only — zero phone number or template content.
    assert "84900000123" not in repr(task_args)
    assert "Secret" not in repr(task_args)

    # Audit metadata never contains phone number or template values.
    audit_entries = list(
        db_session.scalars(select(AuditLog).where(AuditLog.entity == "zalo_message"))
    )
    for entry in audit_entries:
        assert "84900000123" not in repr(entry.details)
        assert "Secret" not in repr(entry.details)

    @contextmanager
    def fake_worker_session():
        yield db_session

    monkeypatch.setattr(zalo_worker, "worker_session", fake_worker_session)
    observed_status: list[str] = []

    def fake_send_template(*_a, **_k):
        db_session.expire_all()
        observed_status.append(db_session.get_one(ZaloMessage, msg_id).status)
        return "zalo-ext-777"

    send_mock = Mock(side_effect=fake_send_template)
    monkeypatch.setattr(zalo_client, "send_template", send_mock)

    # Stale tracking_id is ignored safely.
    zalo_worker.send_zalo_message(str(msg_id), "wrong-tracking-id", task_args[2])
    send_mock.assert_not_called()

    # Matching tracking_id transitions to 'sending' before outbound HTTP and sends once.
    zalo_worker.send_zalo_message(*task_args)
    zalo_worker.send_zalo_message(*task_args)
    send_mock.assert_called_once()
    assert observed_status == ["sending"]

    row = db_session.get_one(ZaloMessage, msg_id)
    assert row.status == "sent"
    assert row.external_message_id == "zalo-ext-777"
    assert row.sent_at is not None

    # Hourly cap blocks a second message when limit == 1.
    monkeypatch.setattr(get_settings(), "zalo_zns_rate_limit_per_hour", 1)
    second = client.post(
        f"/api/v1/applications/{data.application.id}/zalo-messages",
        json={
            "template_id": str(tpl.id),
            "template_data": {"candidate_name": "Ứng viên Giả 2", "time_slot": "15:00"},
        },
        headers=headers,
    ).json()["id"]
    client.post(f"/api/v1/zalo/messages/{second}/send", headers=headers)
    second_args = dispatched.call_args.kwargs["args"]
    zalo_worker.send_zalo_message(*second_args)
    second_row = db_session.get_one(ZaloMessage, UUID(second))
    assert second_row.status == "failed"
    assert second_row.error_code == "ZALO_RATE_LIMITED"

    # Cancel a draft before send.
    third = client.post(
        f"/api/v1/applications/{data.application.id}/zalo-messages",
        json={
            "template_id": str(tpl.id),
            "template_data": {"candidate_name": "Ứng viên Giả 3", "time_slot": "16:00"},
        },
        headers=headers,
    ).json()["id"]
    cancelled = client.post(f"/api/v1/zalo/messages/{third}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    # T29 purge scrubs phone, template_data, external_message_id, and error_code.
    now = datetime.now(UTC)
    freeze_candidate(db_session, data.candidate.id, now)
    purge_candidate(
        db_session, LocalStorage(tmp_path / "t51"), data.candidate.id, actor_id=account.id, now=now
    )
    db_session.refresh(row)
    assert row.to_phone is None
    assert row.template_data is None
    assert row.tracking_id is None
    assert row.external_message_id is None
    assert row.error_code is None
    assert row.scheduled_for is None
    assert row.status == "cancelled"
    assert row.deleted_at is not None


def test_zalo_db_secret_store_survives_redis_flush_and_env_rebootstrap(db_session):
    settings = get_settings().model_copy(
        update={
            "secret_key": SecretStr("synthetic-signing-key-at-least-32-bytes-long"),
            "zalo_oa_app_id": "app-durable-52",
            "zalo_oa_secret_key": SecretStr("SECRET_ZALO_APP_52"),
            "zalo_oa_refresh_token": SecretStr("ENV_SEED_REFRESH_V1"),
        }
    )

    @contextmanager
    def db_scope():
        yield db_session

    store = zalo_client.DbSecretStore(db_scope)
    redis = _FakeRedis()
    sent_refresh_tokens: list[str] = []

    def handler(req: httpx.Request) -> httpx.Response:
        body = req.content.decode()
        for part in body.split("&"):
            if part.startswith("refresh_token="):
                sent_refresh_tokens.append(part.split("=", 1)[1])
        idx = len(sent_refresh_tokens)
        return httpx.Response(
            200,
            json={
                "access_token": f"ACCESS_{idx}",
                "refresh_token": f"ROTATED_REFRESH_{idx}",
                "expires_in": 3600,
            },
        )

    transport = httpx.MockTransport(handler)
    token1 = zalo_client.get_oa_access_token(
        settings, transport=transport, redis_client=redis, secret_store=store
    )
    assert token1 == "ACCESS_1"
    assert sent_refresh_tokens == ["ENV_SEED_REFRESH_V1"]

    # Durable PostgreSQL row holds only sealed ciphertext, never plaintext.
    rows = list(db_session.scalars(select(IntegrationSecret)))
    assert len(rows) == 1
    assert "ROTATED_REFRESH_1" not in rows[0].sealed_value
    assert rows[0].expires_at is not None

    # Even after a complete Redis flush, the next refresh reads ROTATED_REFRESH_1 from PostgreSQL.
    redis.store.clear()
    token2 = zalo_client.get_oa_access_token(
        settings,
        force_refresh=True,
        transport=transport,
        redis_client=redis,
        secret_store=store,
    )
    assert token2 == "ACCESS_2"
    assert sent_refresh_tokens == ["ENV_SEED_REFRESH_V1", "ROTATED_REFRESH_1"]

    # Re-bootstrapping ZALO_OA_REFRESH_TOKEN in env cleanly supersedes stale persisted rotations.
    rebootstrapped = settings.model_copy(
        update={"zalo_oa_refresh_token": SecretStr("ENV_SEED_REFRESH_V2")}
    )
    token3 = zalo_client.get_oa_access_token(
        rebootstrapped,
        transport=transport,
        redis_client=redis,
        secret_store=store,
    )
    assert token3 == "ACCESS_3"
    assert sent_refresh_tokens == [
        "ENV_SEED_REFRESH_V1",
        "ROTATED_REFRESH_1",
        "ENV_SEED_REFRESH_V2",
    ]


def test_recover_stuck_zalo_messages_only_fails_expired_sending_rows(db_session, account, zalo_env):
    data, tpl, _ = zalo_env
    now = datetime.now(UTC)
    stuck = ZaloMessage(
        application_id=data.application.id,
        template_id=tpl.id,
        to_phone="84900000123",
        template_data={"candidate_name": "Giả 1", "time_slot": "09:00"},
        tracking_id="trk-stuck-1",
        status="sending",
        created_by=account.id,
        confirmed_by=account.id,
        confirmed_at=now - timedelta(minutes=10),
        scheduled_for=now - timedelta(minutes=10),
        updated_at=now - timedelta(minutes=6),
    )
    fresh = ZaloMessage(
        application_id=data.application.id,
        template_id=tpl.id,
        to_phone="84900000123",
        template_data={"candidate_name": "Giả 2", "time_slot": "10:00"},
        tracking_id="trk-fresh-1",
        status="sending",
        created_by=account.id,
        confirmed_by=account.id,
        confirmed_at=now - timedelta(minutes=2),
        scheduled_for=now - timedelta(minutes=2),
        updated_at=now - timedelta(minutes=2),
    )
    db_session.add_all([stuck, fresh])
    db_session.commit()

    recovered = zalo_worker.recover_stuck_messages(db_session, now)
    assert recovered == 1

    db_session.refresh(stuck)
    db_session.refresh(fresh)
    assert stuck.status == "failed"
    assert stuck.error_code == "ZALO_WORKER_TIMEOUT"
    assert stuck.scheduled_for is None
    assert fresh.status == "sending"
    assert fresh.error_code is None
