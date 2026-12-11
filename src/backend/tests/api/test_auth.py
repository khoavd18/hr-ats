from contextlib import contextmanager
from datetime import timedelta
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import jwt
import pytest
from sqlalchemy import select

from app.core import security
from app.core.config import Settings, get_settings
from app.models.activity import AuditLog
from app.models.users import PasswordResetToken, User, UserRole, UserSession
from app.workers import password_reset as password_reset_worker
from tests.auth_helpers import PASSWORD, csrf_headers, sign_in


def _bind_worker_session(monkeypatch, db_session):
    @contextmanager
    def _scope():
        yield db_session

    monkeypatch.setattr(password_reset_worker, "worker_session", _scope)


def test_login_normalizes_email_and_sets_cookie_attributes(client, account, caplog):
    response = sign_in(client, " AUTH-USER@EXAMPLE.INVALID ")
    assert response.status_code == 200
    assert response.json()["id"] == str(account.id)
    assert "password_hash" not in response.text
    assert "auth_version" not in response.text
    cookies = response.headers.get_list("set-cookie")
    for name in ("access_token", "refresh_token"):
        cookie = next(value for value in cookies if value.startswith(name + "="))
        assert "HttpOnly" in cookie and "SameSite=lax" in cookie and "Path=/" in cookie
    access = security.decode_token(client.cookies["access_token"], "access", get_settings())
    refresh = security.decode_token(client.cookies["refresh_token"], "refresh", get_settings())
    assert access["exp"] - access["iat"] == 1800
    assert refresh["exp"] - refresh["iat"] == 604800
    assert access["sid"] == refresh["sid"]
    assert access["sver"] == refresh["sver"] == 0
    assert client.get("/api/v1/auth/me").status_code == 200
    assert account.last_login_at is not None
    assert account.password_hash.startswith("$argon2id$")
    assert PASSWORD not in caplog.text
    assert account.email not in caplog.text
    assert client.cookies["access_token"] not in caplog.text


def test_wrong_unknown_and_inactive_credentials_have_same_response(client, account, db_session):
    wrong = sign_in(client, password="wrong-synthetic")
    missing = sign_in(client, email="missing@example.invalid")
    account.is_active = False
    db_session.commit()
    inactive = sign_in(client)
    assert wrong.status_code == missing.status_code == inactive.status_code == 401
    assert wrong.json() == missing.json() == inactive.json()


def test_fifth_failure_locks_for_15_minutes_and_unlocks_after_expiry(
    client, account, db_session, monkeypatch
):
    now = security.utcnow()
    monkeypatch.setattr(security, "utcnow", lambda: now)
    for _ in range(4):
        assert sign_in(client, password="wrong-synthetic").status_code == 401
    assert sign_in(client, password="wrong-synthetic").status_code == 423
    db_session.refresh(account)
    assert account.failed_login_attempts == 5
    assert account.locked_until == now + timedelta(minutes=15)
    assert sign_in(client).status_code == 423
    monkeypatch.setattr(security, "utcnow", lambda: now + timedelta(minutes=15))
    assert sign_in(client).status_code == 200
    assert account.failed_login_attempts == 0 and account.locked_until is None


def test_success_resets_failures_and_supports_multi_device_sessions(client, account):
    assert sign_in(client, password="wrong-synthetic").status_code == 401
    assert sign_in(client).status_code == 200
    device_one = dict(client.cookies)
    assert account.failed_login_attempts == 0

    # Logging in on a second device preserves the first device's session.
    client.cookies.clear()
    assert sign_in(client).status_code == 200
    device_two = dict(client.cookies)

    sessions_resp = client.get("/api/v1/auth/sessions")
    assert sessions_resp.status_code == 200
    items = sessions_resp.json()["items"]
    assert len(items) == 2
    assert sum(1 for item in items if item["is_current"]) == 1

    # Device one still works independently.
    client.cookies.clear()
    client.cookies.update(device_one)
    assert client.get("/api/v1/auth/me").status_code == 200

    # Logging out device one only revokes device one, not device two.
    assert client.post("/api/v1/auth/logout", headers=csrf_headers(client)).status_code == 204
    client.cookies.update(device_one)
    assert client.get("/api/v1/auth/me").status_code == 401

    client.cookies.clear()
    client.cookies.update(device_two)
    assert client.get("/api/v1/auth/me").status_code == 200


def test_session_management_revoke_single_others_and_logout_all(client, account, db_session):
    other_user = User(
        email="other-session@example.invalid",
        full_name="Tài khoản khác",
        role=UserRole.recruiter,
        password_hash=security.hash_password(PASSWORD),
    )
    db_session.add(other_user)
    db_session.commit()

    # Create a session for another user to check IDOR protection.
    assert sign_in(client, other_user.email).status_code == 200
    other_sid = security.decode_token(client.cookies["access_token"], "access", get_settings())[
        "sid"
    ]

    client.cookies.clear()
    assert sign_in(client).status_code == 200
    s1 = dict(client.cookies)
    s1_id = security.decode_token(s1["access_token"], "access", get_settings())["sid"]

    client.cookies.clear()
    assert sign_in(client).status_code == 200
    s2 = dict(client.cookies)

    client.cookies.clear()
    assert sign_in(client).status_code == 200
    s3 = dict(client.cookies)

    # Cannot revoke another user's session.
    assert (
        client.delete(
            f"/api/v1/auth/sessions/{other_sid}", headers=csrf_headers(client)
        ).status_code
        == 404
    )

    # Revoke specific session s1 from s3.
    assert (
        client.delete(f"/api/v1/auth/sessions/{s1_id}", headers=csrf_headers(client)).status_code
        == 204
    )
    client.cookies.clear()
    client.cookies.update(s1)
    assert client.get("/api/v1/auth/me").status_code == 401

    # Revoke others from s3 -> s2 revoked, s3 remains valid.
    client.cookies.clear()
    client.cookies.update(s3)
    revoked_others = client.post(
        "/api/v1/auth/sessions/revoke-others", headers=csrf_headers(client)
    )
    assert revoked_others.status_code == 200
    assert revoked_others.json() == {"revoked_count": 1}

    client.cookies.clear()
    client.cookies.update(s2)
    assert client.get("/api/v1/auth/me").status_code == 401

    client.cookies.clear()
    client.cookies.update(s3)
    assert client.get("/api/v1/auth/me").status_code == 200

    # Logout-all revokes current session too and clears all auth cookies.
    logout_all_resp = client.post("/api/v1/auth/logout-all", headers=csrf_headers(client))
    assert logout_all_resp.status_code == 204
    cleared = logout_all_resp.headers.get_list("set-cookie")
    for name in ("access_token", "refresh_token", "csrf_token"):
        assert any(c.startswith(name + '=""') and "Max-Age=0" in c for c in cleared)
    client.cookies.clear()
    client.cookies.update(s3)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_session_cap_evicts_oldest_session(client, account):
    first_cookies = None
    for idx in range(11):
        client.cookies.clear()
        assert sign_in(client).status_code == 200
        if idx == 0:
            first_cookies = dict(client.cookies)
    sessions_resp = client.get("/api/v1/auth/sessions")
    assert sessions_resp.status_code == 200
    assert len(sessions_resp.json()["items"]) == 10
    assert first_cookies is not None
    client.cookies.clear()
    client.cookies.update(first_cookies)
    assert client.get("/api/v1/auth/me").status_code == 401


def test_refresh_rotates_and_rejects_replay_and_kills_compromised_session(client, account):
    sign_in(client)
    other_device = dict(client.cookies)

    client.cookies.clear()
    sign_in(client)
    old_access = client.cookies["access_token"]
    old_refresh = client.cookies["refresh_token"]
    old_csrf = client.cookies["csrf_token"]
    response = client.post("/api/v1/auth/refresh", headers=csrf_headers(client))
    assert response.status_code == 200
    new_cookies = dict(client.cookies)
    assert client.cookies["access_token"] != old_access
    assert client.cookies["refresh_token"] != old_refresh
    assert client.cookies["csrf_token"] != old_csrf
    assert client.get("/api/v1/auth/me").status_code == 200

    # Replaying old refresh token returns 401 and revokes that session.
    client.cookies.clear()
    client.cookies.update(
        {"access_token": old_access, "refresh_token": old_refresh, "csrf_token": old_csrf}
    )
    assert (
        client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": old_csrf}).status_code == 401
    )
    assert client.get("/api/v1/auth/me").status_code == 401

    # Newer tokens of the replayed session are also revoked, while other_device survives.
    client.cookies.clear()
    client.cookies.update(new_cookies)
    assert client.get("/api/v1/auth/me").status_code == 401

    client.cookies.clear()
    client.cookies.update(other_device)
    assert client.get("/api/v1/auth/me").status_code == 200


def test_logout_revokes_copied_tokens_and_clears_cookies(client, account):
    sign_in(client)
    copied = dict(client.cookies)
    client.cookies.delete("access_token")
    response = client.post("/api/v1/auth/logout", headers=csrf_headers(client))
    assert response.status_code == 204
    assert not dict(client.cookies)
    client.cookies.update(copied)
    assert client.get("/api/v1/auth/me").status_code == 401
    assert client.post("/api/v1/auth/refresh", headers=csrf_headers(client)).status_code == 401


@pytest.mark.parametrize(
    "method,path",
    [
        ("POST", "login"),
        ("POST", "logout"),
        ("POST", "logout-all"),
        ("POST", "refresh"),
        ("POST", "change-password"),
        ("POST", "sessions/revoke-others"),
        ("DELETE", f"sessions/{uuid4()}"),
        ("POST", "forgot-password"),
        ("POST", "reset-password"),
    ],
)
def test_auth_mutations_require_csrf(client, account, method, path):
    sign_in(client)
    kwargs = {"json": {}} if method == "POST" else {}
    response = client.request(method, "/api/v1/auth/" + path, **kwargs)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CSRF_INVALID"


def test_csrf_rejects_mismatch_forgery_other_session_and_wrong_origin(client, account):
    sign_in(client)
    current = client.cookies["csrf_token"]
    sid = security.decode_token(client.cookies["access_token"], "access", get_settings())["sid"]
    assert client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": "wrong"}).status_code == 403
    assert (
        client.post(
            "/api/v1/auth/refresh",
            headers={"X-CSRF-Token": current, "Origin": "https://example.invalid"},
        ).status_code
        == 403
    )
    for token in ("forged.forged", security.new_csrf(get_settings())):
        client.cookies.clear()
        client.cookies.update(
            {
                "csrf_token": token,
                "refresh_token": security.encode_token(
                    account,
                    "refresh",
                    current,
                    get_settings(),
                    session_id=security.UUID(sid),
                    session_version=0,
                ),
            },
        )
        assert (
            client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": token}).status_code == 403
        )


def test_change_password_verifies_old_password_and_revokes_all_sessions(client, account):
    sign_in(client)
    other_device = dict(client.cookies)
    client.cookies.clear()
    sign_in(client)
    old_cookies = dict(client.cookies)
    body = {"current_password": "wrong-synthetic", "new_password": "new-synthetic-password"}
    assert (
        client.post(
            "/api/v1/auth/change-password", json=body, headers=csrf_headers(client)
        ).status_code
        == 400
    )
    body["current_password"] = PASSWORD
    assert (
        client.post(
            "/api/v1/auth/change-password", json=body, headers=csrf_headers(client)
        ).status_code
        == 204
    )
    for stale in (old_cookies, other_device):
        client.cookies.clear()
        client.cookies.update(stale)
        assert client.get("/api/v1/auth/me").status_code == 401
    assert sign_in(client).status_code == 401
    assert sign_in(client, password=body["new_password"]).status_code == 200


def test_forgot_and_reset_password_flow_anti_enumeration_and_revocation(
    client, account, db_session, email_outbox, monkeypatch, caplog
):
    _bind_worker_session(monkeypatch, db_session)
    # Create an active session and lock the account to verify reset clears both.
    assert sign_in(client).status_code == 200
    stale_cookies = dict(client.cookies)
    account.failed_login_attempts = 5
    account.locked_until = security.utcnow() + timedelta(minutes=15)
    db_session.commit()

    client.cookies.clear()
    assert client.get("/api/v1/auth/csrf").status_code == 204

    # Unknown email returns identical 202 and sends zero emails.
    missing_resp = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@example.invalid"},
        headers=csrf_headers(client),
    )
    assert missing_resp.status_code == 202
    assert len(email_outbox) == 0

    dispatched: list[tuple[tuple, dict]] = []
    original_apply = password_reset_worker.send_password_reset_email.apply_async

    def capture_apply(*args, **kwargs):
        dispatched.append((args, kwargs))
        return original_apply(*args, **kwargs)

    monkeypatch.setattr(
        password_reset_worker.send_password_reset_email, "apply_async", capture_apply
    )

    # Active email returns identical 202 and sends 1 reset email.
    valid_resp = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": account.email.upper()},
        headers=csrf_headers(client),
    )
    assert valid_resp.status_code == 202
    assert valid_resp.json() == missing_resp.json()
    assert len(email_outbox) == 1

    mail = email_outbox[0]
    assert mail["To"] == account.email
    body_text = mail.get_body(preferencelist=("plain",)).get_content()
    reset_line = next(line for line in body_text.splitlines() if "/reset-password#token=" in line)
    raw_token = parse_qs(urlsplit(reset_line.strip()).fragment)["token"][0]

    # Raw token must never appear in Celery task args or kwargs.
    assert len(dispatched) == 1
    assert len(dispatched[0][1]["args"]) == 1
    assert raw_token not in repr(dispatched)
    assert dispatched[0][1].get("argsrepr") == "('[redacted]',)"

    # Immediate repeat request hits per-account cooldown: still 202, no second email, token intact.
    cooldown_resp = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": account.email},
        headers=csrf_headers(client),
    )
    assert cooldown_resp.status_code == 202
    assert len(email_outbox) == 1

    # DB stores only HMAC digest, never the plaintext token; logs never contain token/email.
    stored_token = db_session.scalar(
        select(PasswordResetToken).where(PasswordResetToken.user_id == account.id)
    )
    assert stored_token is not None
    assert stored_token.token_hash != raw_token
    assert raw_token not in caplog.text
    assert account.email not in caplog.text

    # Complete reset with new password.
    new_pw = "brand-new-synthetic-password"
    reset_resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": new_pw},
        headers=csrf_headers(client),
    )
    assert reset_resp.status_code == 204
    assert new_pw not in caplog.text

    # Replay of same reset token fails with 400.
    assert client.get("/api/v1/auth/csrf").status_code == 204
    replay_resp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "another-synthetic-password"},
        headers=csrf_headers(client),
    )
    assert replay_resp.status_code == 400
    assert replay_resp.json()["error"]["code"] == "INVALID_RESET_TOKEN"

    # Old session revoked; account unlocked; new password logs in.
    client.cookies.clear()
    client.cookies.update(stale_cookies)
    assert client.get("/api/v1/auth/me").status_code == 401
    assert sign_in(client, password=PASSWORD).status_code == 401
    assert sign_in(client, password=new_pw).status_code == 200

    # Audit trail records both request and completion.
    actions = list(
        db_session.scalars(
            select(AuditLog.action).where(
                AuditLog.entity == "user", AuditLog.entity_id == account.id
            )
        ).all()
    )
    assert "auth.password_reset_requested" in actions
    assert "auth.password_reset_completed" in actions


def test_seal_reset_token_round_trip_and_tamper_rejection():
    settings = get_settings()
    token_id = uuid4()
    other_id = uuid4()
    sealed = security.seal_reset_token(token_id, "synthetic-raw-token-value", settings)
    assert "synthetic-raw-token-value" not in sealed
    assert security.open_reset_token(token_id, sealed, settings) == "synthetic-raw-token-value"
    assert security.open_reset_token(other_id, sealed, settings) is None
    tampered = ("A" if sealed[0] != "A" else "B") + sealed[1:]
    assert security.open_reset_token(token_id, tampered, settings) is None


def test_expired_reset_token_is_rejected(client, account, db_session, monkeypatch):
    now = security.utcnow()
    monkeypatch.setattr(security, "utcnow", lambda: now)
    raw_token, digest = security.new_reset_token(get_settings())
    db_session.add(
        PasswordResetToken(
            user_id=account.id,
            token_hash=digest,
            created_at=now - timedelta(minutes=31),
            expires_at=now - timedelta(minutes=1),
        )
    )
    db_session.commit()

    assert client.get("/api/v1/auth/csrf").status_code == 204
    response = client.post(
        "/api/v1/auth/reset-password",
        json={"token": raw_token, "new_password": "valid-synthetic-password"},
        headers=csrf_headers(client),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_RESET_TOKEN"


def test_password_reset_endpoints_are_rate_limited(client):
    assert client.get("/api/v1/auth/csrf").status_code == 204
    headers = csrf_headers(client)
    for _ in range(10):
        resp = client.post(
            "/api/v1/auth/forgot-password",
            json={"email": "nobody@example.invalid"},
            headers=headers,
        )
        assert resp.status_code == 202
    limited = client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "nobody@example.invalid"},
        headers=headers,
    )
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"


@pytest.mark.parametrize(
    "fault",
    ["expired", "wrong_type", "wrong_signature", "missing_claim", "missing_user", "missing_sid"],
)
def test_invalid_access_tokens_are_401(client, account, db_session, fault):
    settings = get_settings()
    user_session = UserSession(
        user_id=account.id,
        refresh_version=0,
        device_label="Test",
        expires_at=security.utcnow() + timedelta(days=7),
    )
    db_session.add(user_session)
    db_session.commit()
    token = security.encode_token(
        account,
        "access",
        "synthetic-csrf",
        settings,
        session_id=user_session.id,
        session_version=0,
    )
    payload = jwt.decode(
        token, settings.secret_key.get_secret_value(), algorithms=["HS256"], audience="hr-ats-web"
    )
    if fault == "expired":
        payload["exp"] = 1
    elif fault == "wrong_type":
        payload["type"] = "refresh"
    elif fault == "missing_claim":
        del payload["ver"]
    elif fault == "missing_sid":
        del payload["sid"]
    elif fault == "missing_user":
        payload["sub"] = str(uuid4())
    key = (
        "another-synthetic-key-for-tests-only"
        if fault == "wrong_signature"
        else settings.secret_key.get_secret_value()
    )
    client.cookies.set("access_token", jwt.encode(payload, key, algorithm="HS256"))
    assert client.get("/api/v1/auth/me").status_code == 401


def test_production_cookies_are_secure():
    from fastapi import Response

    from app.api.auth import set_session

    user = User(id=uuid4(), auth_version=0)
    response = Response()
    set_session(
        response,
        user,
        Settings(app_env="prod", secret_key="synthetic-production-key-for-tests-only"),
        session_id=uuid4(),
        session_version=0,
    )
    assert all("Secure" in value for value in response.headers.getlist("set-cookie"))


def test_config_requires_authentication(client, account):
    assert client.get("/api/v1/config/public").status_code == 401
    sign_in(client)
    assert client.get("/api/v1/config/public").status_code == 200


def test_login_issuance_cannot_adopt_a_later_sessions_version(client, account, monkeypatch):
    from app.services import auth

    original_login = auth.login

    def login_then_global_revoke(session, email, password, **kwargs):
        user, version, sid, sver = original_login(session, email, password, **kwargs)
        # A concurrent password reset / revoke commits before the response encodes its JWTs.
        user.auth_version += 1
        session.commit()
        return user, version, sid, sver

    monkeypatch.setattr(auth, "login", login_then_global_revoke)
    assert sign_in(client).status_code == 200
    claims = security.decode_token(client.cookies["access_token"], "access", get_settings())
    assert claims["ver"] + 1 == account.auth_version
    unauthorized_resp = client.get("/api/v1/auth/me")
    assert unauthorized_resp.status_code == 401
    assert unauthorized_resp.headers.get("cache-control") == "no-store"


def test_refresh_respects_absolute_30_day_session_cap(client, account, db_session):
    assert sign_in(client).status_code == 200
    sid = security.UUID(
        security.decode_token(client.cookies["refresh_token"], "refresh", get_settings())["sid"]
    )
    row = db_session.get_one(UserSession, sid)
    # 2 days left before absolute 30-day cap -> sliding refresh must clamp, not push +7 days.
    now = security.utcnow()
    row.created_at = now - timedelta(days=28)
    db_session.commit()
    res = client.post("/api/v1/auth/refresh", headers=csrf_headers(client))
    assert res.status_code == 200
    db_session.refresh(row)
    assert row.expires_at <= row.created_at + timedelta(seconds=security.MAX_SESSION_SECONDS)

    # Once past the absolute 30-day cap, refresh revokes the session and rejects with 401.
    row.created_at = now - timedelta(days=31)
    db_session.commit()
    expired = client.post("/api/v1/auth/refresh", headers=csrf_headers(client))
    assert expired.status_code == 401
    assert expired.headers.get("cache-control") == "no-store"
    db_session.refresh(row)
    assert row.revoked_at is not None


def test_change_password_is_rate_limited_per_user(client, account):
    assert sign_in(client).status_code == 200
    headers = csrf_headers(client)
    body = {"current_password": "wrong-synthetic", "new_password": "new-synthetic-password"}
    for _ in range(10):
        resp = client.post("/api/v1/auth/change-password", json=body, headers=headers)
        assert resp.status_code == 400
    limited = client.post("/api/v1/auth/change-password", json=body, headers=headers)
    assert limited.status_code == 429
    assert limited.json()["error"]["code"] == "RATE_LIMITED"
    assert limited.headers.get("cache-control") == "no-store"


def test_purge_expired_auth_records_deletes_only_stale_rows(account, db_session):
    from app.services import auth

    now = security.utcnow()
    old = now - timedelta(days=35)
    recent = now - timedelta(days=5)
    stale_session = UserSession(
        user_id=account.id,
        created_at=old - timedelta(days=7),
        last_seen_at=old - timedelta(days=7),
        expires_at=old,
    )
    recent_revoked = UserSession(
        user_id=account.id,
        created_at=recent,
        last_seen_at=recent,
        expires_at=now + timedelta(days=2),
        revoked_at=recent,
    )
    active_session = UserSession(
        user_id=account.id,
        created_at=recent,
        last_seen_at=now,
        expires_at=now + timedelta(days=7),
    )
    stale_token = PasswordResetToken(
        user_id=account.id,
        token_hash="1" * 64,
        created_at=old,
        expires_at=old + timedelta(minutes=30),
    )
    recent_token = PasswordResetToken(
        user_id=account.id,
        token_hash="2" * 64,
        created_at=recent,
        expires_at=recent + timedelta(minutes=30),
        used_at=recent,
    )
    db_session.add_all([stale_session, recent_revoked, active_session, stale_token, recent_token])
    db_session.commit()

    del_sessions, del_tokens = auth.purge_expired_auth_records(db_session, now=now)
    assert (del_sessions, del_tokens) == (1, 1)
    remaining_sids = set(db_session.scalars(select(UserSession.id)).all())
    assert remaining_sids == {recent_revoked.id, active_session.id}
    remaining_hashes = set(db_session.scalars(select(PasswordResetToken.token_hash)).all())
    assert remaining_hashes == {"2" * 64}
