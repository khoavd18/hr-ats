"""T54: Admin-only connection diagnostics (SMTP/IMAP/Zalo), sanitization, audit, and rate limit."""

import smtplib

from pydantic import SecretStr
from sqlalchemy import select

from app.core.config import get_settings
from app.email import inbound as email_inbound
from app.email import smtp as email_smtp
from app.models import AuditLog
from app.models.users import UserRole
from app.zalo import client as zalo_client
from tests.auth_helpers import csrf_headers, sign_in


def test_connection_diagnostics_enforces_admin_rbac_and_validates_target(
    client, db_session, account, monkeypatch
):
    probe_called = False

    def fail_if_called(*_a, **_k):
        nonlocal probe_called
        probe_called = True

    monkeypatch.setattr(email_smtp, "verify_connection", fail_if_called)

    for role in (UserRole.lead, UserRole.recruiter):
        account.role = role
        db_session.commit()
        sign_in(client)
        res = client.post(
            "/api/v1/settings/operations/connections/smtp/test",
            headers=csrf_headers(client),
        )
        assert res.status_code == 403
        assert probe_called is False

    account.role = UserRole.admin
    db_session.commit()
    sign_in(client)
    bad = client.post(
        "/api/v1/settings/operations/connections/evil/test",
        headers=csrf_headers(client),
    )
    assert bad.status_code == 422


def test_connection_diagnostics_probes_smtp_imap_zalo_sanitizes_errors_and_audits(
    client, db_session, account, monkeypatch
):
    account.role = UserRole.admin
    db_session.commit()
    sign_in(client)
    headers = csrf_headers(client)
    settings = get_settings()

    # Disabled IMAP & Zalo return status="disabled" without opening any socket.
    imap_off = client.post("/api/v1/settings/operations/connections/imap/test", headers=headers)
    assert imap_off.status_code == 200
    assert imap_off.headers["cache-control"] == "no-store"
    assert imap_off.headers["x-content-type-options"] == "nosniff"
    assert imap_off.json()["status"] == "disabled"
    assert imap_off.json()["code"] == "IMAP_DISABLED"

    zalo_off = client.post("/api/v1/settings/operations/connections/zalo/test", headers=headers)
    assert zalo_off.status_code == 200
    assert zalo_off.json()["status"] == "disabled"
    assert zalo_off.json()["code"] == "ZALO_DISABLED"

    # SMTP ok, TLS required (530), auth failure (535 sanitized), and connection error sanitized.
    monkeypatch.setattr(email_smtp, "verify_connection", lambda _s: None)
    smtp_ok = client.post("/api/v1/settings/operations/connections/smtp/test", headers=headers)
    assert smtp_ok.status_code == 200
    assert smtp_ok.json()["status"] == "ok"
    assert smtp_ok.json()["code"] == "SMTP_OK"

    def raise_530(_s):
        raise smtplib.SMTPAuthenticationError(530, b"TLS required")

    monkeypatch.setattr(email_smtp, "verify_connection", raise_530)
    smtp_tls = client.post("/api/v1/settings/operations/connections/smtp/test", headers=headers)
    assert smtp_tls.status_code == 200
    assert smtp_tls.json()["status"] == "error"
    assert smtp_tls.json()["code"] == "SMTP_TLS_REQUIRED"

    def raise_535(_s):
        raise smtplib.SMTPAuthenticationError(535, b"SUPER_SECRET_SMTP_PASS_LEAK")

    monkeypatch.setattr(email_smtp, "verify_connection", raise_535)
    smtp_auth = client.post("/api/v1/settings/operations/connections/smtp/test", headers=headers)
    assert smtp_auth.status_code == 200
    assert smtp_auth.json()["status"] == "error"
    assert smtp_auth.json()["code"] == "SMTP_AUTH_FAILED"
    assert "SUPER_SECRET_SMTP_PASS_LEAK" not in smtp_auth.text

    def raise_net(_s):
        raise OSError("cannot reach 10.99.88.77")

    monkeypatch.setattr(email_smtp, "verify_connection", raise_net)
    smtp_net = client.post("/api/v1/settings/operations/connections/smtp/test", headers=headers)
    assert smtp_net.status_code == 200
    assert smtp_net.json()["code"] == "SMTP_CONNECTION_FAILED"
    assert "10.99.88.77" not in smtp_net.text

    # Enabled IMAP: folder unavailable & success.
    monkeypatch.setattr(settings, "imap_enabled", True)
    monkeypatch.setattr(settings, "imap_host", "imap.example.invalid")
    monkeypatch.setattr(settings, "imap_user", "hr@example.invalid")
    monkeypatch.setattr(settings, "imap_password", SecretStr("synthetic-imap-pass"))

    def raise_folder(_s):
        raise LookupError("IMAP_FOLDER_UNAVAILABLE")

    monkeypatch.setattr(email_inbound, "verify_connection", raise_folder)
    imap_folder = client.post("/api/v1/settings/operations/connections/imap/test", headers=headers)
    assert imap_folder.status_code == 200
    assert imap_folder.json()["code"] == "IMAP_FOLDER_UNAVAILABLE"

    monkeypatch.setattr(email_inbound, "verify_connection", lambda _s: None)
    imap_ok = client.post("/api/v1/settings/operations/connections/imap/test", headers=headers)
    assert imap_ok.status_code == 200
    assert imap_ok.json()["status"] == "ok"
    assert imap_ok.json()["code"] == "IMAP_OK"

    # Enabled Zalo: upstream HTTP status code is clamped to fixed ZALO_OAUTH_FAILED, then ok.
    monkeypatch.setattr(settings, "zalo_zns_enabled", True)

    def raise_zalo(*_a, **_k):
        raise zalo_client.ZaloClientError("ZALO_HTTP_502")

    monkeypatch.setattr(zalo_client, "get_oa_access_token", raise_zalo)
    zalo_fail = client.post("/api/v1/settings/operations/connections/zalo/test", headers=headers)
    assert zalo_fail.status_code == 200
    assert zalo_fail.json()["status"] == "error"
    assert zalo_fail.json()["code"] == "ZALO_OAUTH_FAILED"
    assert "502" not in zalo_fail.text

    monkeypatch.setattr(zalo_client, "get_oa_access_token", lambda *_a, **_k: "TOK")
    zalo_ok = client.post("/api/v1/settings/operations/connections/zalo/test", headers=headers)
    assert zalo_ok.status_code == 200
    assert zalo_ok.json()["status"] == "ok"
    assert zalo_ok.json()["code"] == "ZALO_OK"
    assert zalo_ok.json()["auth_mode"] == "zalo_oa_v4"

    # Audit entries contain metadata only, never secrets.
    audits = list(
        db_session.scalars(select(AuditLog).where(AuditLog.action == "operations.connection_test"))
    )
    assert len(audits) == 10
    for entry in audits:
        assert "SUPER_SECRET" not in repr(entry.details)
        assert "synthetic-imap-pass" not in repr(entry.details)

    # 11th probe within 60 seconds hits the admin rate limit (429).
    rate_limited = client.post("/api/v1/settings/operations/connections/smtp/test", headers=headers)
    assert rate_limited.status_code == 429
    assert rate_limited.json()["error"]["code"] == "RATE_LIMITED"
