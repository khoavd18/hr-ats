"""T50: unit tests for Google / Microsoft 365 XOAUTH2 email auth (no live network)."""

import base64
import imaplib
import smtplib
from email.message import EmailMessage as MIMEMessage
from pathlib import Path
from unittest.mock import Mock
from uuid import uuid4

import httpx
import pytest
from pydantic import SecretStr, ValidationError

from app.core.config import Settings
from app.core.security import open_reset_token, open_scoped_secret, seal_reset_token
from app.email import inbound, oauth2, smtp
from app.scripts import preflight


class _FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, tuple[str, int | None]] = {}

    def get(self, key: str) -> str | None:
        entry = self.store.get(key)
        return entry[0] if entry else None

    def set(self, key: str, value: str, ex: int | None = None) -> None:
        self.store[key] = (value, ex)


def _oauth_settings(**overrides) -> Settings:
    base = {
        "secret_key": SecretStr("synthetic-signing-key-at-least-32-bytes-long"),
        "smtp_host": "smtp.gmail.example.invalid",
        "smtp_port": 587,
        "smtp_user": "hr@example.invalid",
        "smtp_tls": True,
        "smtp_auth_mode": "google_oauth2",
        "imap_enabled": True,
        "imap_host": "imap.gmail.example.invalid",
        "imap_user": "hr@example.invalid",
        "imap_auth_mode": "google_oauth2",
        "email_oauth_client_id": "synthetic-client-id",
        "email_oauth_client_secret": SecretStr("SUPER_SECRET_CLIENT_VALUE"),
        "email_oauth_refresh_token": SecretStr("SUPER_SECRET_REFRESH_VALUE"),
        "email_oauth_tenant_id": "common",
    }
    base.update(overrides)
    return Settings(**base)


def test_reset_token_remains_compatible_and_domain_separated():
    settings = _oauth_settings()
    token_id = uuid4()
    sealed = seal_reset_token(token_id, "synthetic-reset-value", settings)
    assert open_reset_token(token_id, sealed, settings) == "synthetic-reset-value"
    assert open_scoped_secret(oauth2.SEAL_PURPOSE, str(token_id), sealed, settings) is None


def test_google_token_refresh_and_sealed_redis_cache():
    settings = _oauth_settings()
    redis = _FakeRedis()
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(
            200, json={"access_token": "SYNTHETIC_GOOGLE_ACCESS_1", "expires_in": 3600}
        )

    transport = httpx.MockTransport(handler)
    first = oauth2.get_access_token(
        "google_oauth2", "hr@example.invalid", settings, transport=transport, redis_client=redis
    )
    second = oauth2.get_access_token(
        "google_oauth2", "hr@example.invalid", settings, transport=transport, redis_client=redis
    )
    assert first == second == "SYNTHETIC_GOOGLE_ACCESS_1"
    assert len(calls) == 1
    assert str(calls[0].url) == "https://oauth2.googleapis.com/token"
    assert len(redis.store) == 1
    stored_value, ttl = next(iter(redis.store.values()))
    assert "SYNTHETIC_GOOGLE_ACCESS_1" not in stored_value
    assert ttl == 3300

    # Tampered cached blob triggers a clean refresh.
    only_key = next(iter(redis.store))
    redis.store[only_key] = (stored_value[:-2] + "AA", ttl)
    refreshed = oauth2.get_access_token(
        "google_oauth2", "hr@example.invalid", settings, transport=transport, redis_client=redis
    )
    assert refreshed == "SYNTHETIC_GOOGLE_ACCESS_1"
    assert len(calls) == 2


def test_microsoft_token_endpoint_and_scope():
    tenant = "11111111-2222-3333-4444-555555555555"
    settings = _oauth_settings(
        smtp_auth_mode="microsoft_oauth2",
        imap_auth_mode="microsoft_oauth2",
        email_oauth_tenant_id=tenant,
    )
    seen: list[tuple[str, str]] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append((str(request.url), request.content.decode("utf-8")))
        return httpx.Response(200, json={"access_token": "SYNTHETIC_M365_TOKEN", "expires_in": 900})

    token = oauth2.get_access_token(
        "microsoft_oauth2",
        "hr@example.invalid",
        settings,
        transport=httpx.MockTransport(handler),
        redis_client=_FakeRedis(),
    )
    assert token == "SYNTHETIC_M365_TOKEN"
    assert seen[0][0] == f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
    assert "outlook.office365.com" in seen[0][1]


@pytest.mark.parametrize(
    "bad_tenant",
    [
        "../evil.invalid",
        "common?foo=bar",
        "common#frag",
        "user@evil.invalid",
        "tenant/extra",
        "",
        "not_a_domain",
    ],
)
def test_invalid_microsoft_tenant_rejected_in_settings_and_helper(bad_tenant: str):
    with pytest.raises(ValidationError):
        _oauth_settings(smtp_auth_mode="microsoft_oauth2", email_oauth_tenant_id=bad_tenant)
    with pytest.raises(oauth2.OAuth2TokenError):
        oauth2.token_endpoint("microsoft_oauth2", bad_tenant)


def test_error_sanitization_and_control_char_rejection():
    settings = _oauth_settings()

    def failing(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            text="invalid_grant SUPER_SECRET_CLIENT_VALUE SUPER_SECRET_REFRESH_VALUE",
        )

    with pytest.raises(oauth2.OAuth2TokenError) as exc:
        oauth2.get_access_token(
            "google_oauth2",
            "hr@example.invalid",
            settings,
            transport=httpx.MockTransport(failing),
            redis_client=_FakeRedis(),
        )
    assert str(exc.value) == "EMAIL_OAUTH_FAILED"
    assert "SUPER_SECRET" not in str(exc.value)

    for bad in ("hr\r\n@example.invalid", "hr\x01@example.invalid", "hr\x00@example.invalid"):
        with pytest.raises(oauth2.OAuth2TokenError):
            oauth2.build_xoauth2_string(bad, "tok")
        with pytest.raises(oauth2.OAuth2TokenError):
            oauth2.build_xoauth2_string("hr@example.invalid", bad)


def test_smtp_xoauth2_formats_sasl_and_retries_after_334_once(monkeypatch):
    settings = _oauth_settings(smtp_host="127.0.0.1", smtp_tls=False)
    tokens = iter(["STALE_TOKEN", "FRESH_TOKEN"])
    monkeypatch.setattr(smtp, "get_access_token", lambda *_a, **_k: next(tokens))

    class _FakeSMTP:
        def __init__(self, *_a, **_k) -> None:
            self.commands: list[tuple[str, str]] = []
            self.sent = False

        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def ehlo(self):
            return (250, b"ok")

        def docmd(self, cmd: str, args: str = ""):
            self.commands.append((cmd, args))
            if len(self.commands) == 1:
                return (334, b"eyJzdGF0dXMiOiI0MDAifQ==")
            if cmd == "":
                return (535, b"auth failed")
            return (235, b"2.7.0 Accepted")

        def send_message(self, _msg, to_addrs):
            assert to_addrs == ["candidate@example.invalid"]
            self.sent = True
            return {}

    fake = _FakeSMTP()
    monkeypatch.setattr(smtplib, "SMTP", lambda *_a, **_k: fake)
    msg = MIMEMessage()
    msg["Subject"] = "Synthetic"
    smtp.deliver(settings, msg, "candidate@example.invalid")
    assert fake.sent is True
    expected_second = base64.b64encode(
        b"user=hr@example.invalid\x01auth=Bearer FRESH_TOKEN\x01\x01"
    ).decode("ascii")
    assert fake.commands[0][0] == "AUTH"
    assert fake.commands[1] == ("", "")
    assert fake.commands[2] == ("AUTH", f"XOAUTH2 {expected_second}")


def test_smtp_xoauth2_raises_sanitized_auth_error_on_535(monkeypatch):
    settings = _oauth_settings(smtp_host="127.0.0.1", smtp_tls=False)
    monkeypatch.setattr(smtp, "get_access_token", lambda *_a, **_k: "SECRET_TOK")

    class _RejectSMTP:
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def ehlo(self):
            return (250, b"ok")

        def docmd(self, _cmd: str, _args: str = ""):
            return (535, b"SECRET_UPSTREAM_DETAIL")

    monkeypatch.setattr(smtplib, "SMTP", lambda *_a, **_k: _RejectSMTP())
    with pytest.raises(smtplib.SMTPAuthenticationError) as exc:
        smtp.deliver(settings, MIMEMessage(), "candidate@example.invalid")
    assert b"SECRET_TOK" not in exc.value.smtp_error
    assert b"SECRET_UPSTREAM_DETAIL" not in exc.value.smtp_error

    # Non-loopback plaintext SMTP XOAUTH2 is blocked even outside prod.
    remote_plain = _oauth_settings(smtp_host="smtp.gmail.com", smtp_tls=False)
    monkeypatch.setattr(smtplib, "SMTP", lambda *_a, **_k: _RejectSMTP())
    with pytest.raises(smtplib.SMTPAuthenticationError) as tls_exc:
        smtp.deliver(remote_plain, MIMEMessage(), "candidate@example.invalid")
    assert tls_exc.value.smtp_code == 530

    # Mixed providers across SMTP and IMAP are rejected at Settings validation.
    with pytest.raises(ValidationError):
        _oauth_settings(smtp_auth_mode="google_oauth2", imap_auth_mode="microsoft_oauth2")

    # Oversized OAuth2 token response (> 64 KiB) is rejected.
    huge = httpx.MockTransport(lambda _r: httpx.Response(200, content=b"x" * 70_000))
    with pytest.raises(oauth2.OAuth2TokenError):
        oauth2.get_access_token(
            "google_oauth2",
            "hr@example.invalid",
            settings,
            transport=huge,
            redis_client=_FakeRedis(),
        )


def test_imap_xoauth2_aborts_continuation_and_retries_on_imap_error(monkeypatch):
    settings = _oauth_settings()
    tokens = iter(["STALE_IMAP", "FRESH_IMAP"])
    monkeypatch.setattr(inbound, "get_access_token", lambda *_a, **_k: next(tokens))
    exchanges: list[list[bytes]] = []

    class _RetryIMAP:
        def authenticate(self, _mechanism: str, callback):
            sent = [callback(b"")]
            if len(exchanges) == 0:
                sent.append(callback(b"eyJzdGF0dXMiOiI0MDAifQ=="))
                exchanges.append(sent)
                raise inbound.imaplib.IMAP4.error("AUTHENTICATIONFAILED raw detail")
            exchanges.append(sent)
            return ("OK", [b"Success"])

    inbound._authenticate_imap(_RetryIMAP(), settings)  # type: ignore[arg-type]
    assert exchanges == [
        [b"user=hr@example.invalid\x01auth=Bearer STALE_IMAP\x01\x01", b""],
        [b"user=hr@example.invalid\x01auth=Bearer FRESH_IMAP\x01\x01"],
    ]


def test_imap_poll_inbox_uses_xoauth2_without_password(monkeypatch):
    settings = _oauth_settings(imap_password=SecretStr(""))
    assert inbound._imap_credentials_ready(settings) is True
    monkeypatch.setattr(inbound, "get_settings", lambda: settings)
    monkeypatch.setattr(inbound, "get_access_token", lambda *_a, **_k: "IMAP_ACCESS_TOKEN")
    status_mock = Mock()
    monkeypatch.setattr(inbound, "_status", status_mock)
    captured_auth: list[tuple[str, bytes]] = []

    class _FakeIMAP:
        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def authenticate(self, mechanism: str, callback):
            captured_auth.append((mechanism, callback(b"")))
            return ("OK", [b"Success"])

        def select(self, _folder: str):
            return ("OK", [b"0"])

        def uid(self, _cmd: str, _arg: str):
            return ("OK", [b""])

    monkeypatch.setattr(inbound.imaplib, "IMAP4_SSL", lambda *_a, **_k: _FakeIMAP())
    inbound.poll_inbox()
    assert captured_auth == [
        ("XOAUTH2", b"user=hr@example.invalid\x01auth=Bearer IMAP_ACCESS_TOKEN\x01\x01")
    ]
    status_mock.assert_called_once_with(settings, "")


def test_preflight_validates_email_oauth_settings(tmp_path: Path):
    base = {
        "app_env": "prod",
        "secret_key": SecretStr("synthetic-signing-key-at-least-32-bytes-long"),
        "database_url": "postgresql+psycopg://hr:strong-pass@db:5432/hr_ats",
        "redis_url": "redis://:strong-pass@redis:6379/0",
        "storage_local_dir": tmp_path,
        "llm_provider": "openai",
        "llm_model": "gpt-4o-mini",
        "openai_api_key": SecretStr("sk-synthetic"),
        "embedding_provider": "fake",
        "smtp_host": "smtp.gmail.com",
        "smtp_user": "hr@company.example.invalid",
        "smtp_tls": False,
        "smtp_auth_mode": "google_oauth2",
        "email_oauth_client_id": "client-id",
        "email_oauth_client_secret": SecretStr("client-secret"),
        "email_oauth_refresh_token": SecretStr("refresh-token"),
    }
    with pytest.raises(ValidationError):
        Settings(**base)
    no_tls_settings = Settings(**(base | {"smtp_tls": True})).model_copy(update={"smtp_tls": False})
    no_tls = {r.name: r for r in preflight.run_preflight(no_tls_settings, skip_live_deps=True)}
    assert no_tls["email_oauth"].status == "fail"
    assert no_tls["email_oauth"].code == "SMTP_OAUTH_TLS_REQUIRED"

    bad_zalo = {
        r.name: r
        for r in preflight.run_preflight(
            Settings(**(base | {"smtp_tls": True, "zalo_zns_enabled": True})),
            skip_live_deps=True,
        )
    }
    assert bad_zalo["zalo_zns"].status == "fail"
    assert bad_zalo["zalo_zns"].code == "ZALO_CREDENTIALS_MISSING"

    placeholder = {
        r.name: r
        for r in preflight.run_preflight(
            Settings(
                **(base | {"smtp_tls": True, "email_oauth_client_secret": SecretStr("THAY-BANG-x")})
            ),
            skip_live_deps=True,
        )
    }
    assert placeholder["email_oauth"].status == "fail"
    assert placeholder["email_oauth"].code == "EMAIL_OAUTH_CREDENTIALS_MISSING"

    valid = {
        r.name: r
        for r in preflight.run_preflight(
            Settings(**(base | {"smtp_tls": True})), skip_live_deps=True
        )
    }
    assert valid["email_oauth"].status == "ok"
    assert valid["email_oauth"].code == "EMAIL_OAUTH_CONFIG_OK"


def test_split_smtp_and_imap_oauth2_providers_scopes_cache_and_preflight(tmp_path: Path):
    tenant = "22222222-3333-4444-5555-666666666666"
    settings = Settings(
        app_env="prod",
        secret_key=SecretStr("synthetic-signing-key-at-least-32-bytes-long"),
        database_url="postgresql+psycopg://hr:strong-pass@db:5432/hr_ats",
        redis_url="redis://:strong-pass@redis:6379/0",
        storage_local_dir=tmp_path,
        llm_provider="openai",
        llm_model="gpt-4o-mini",
        openai_api_key=SecretStr("sk-synthetic"),
        embedding_provider="fake",
        smtp_host="smtp.gmail.com",
        smtp_user="hr@company.example.invalid",
        smtp_tls=True,
        smtp_auth_mode="google_oauth2",
        smtp_oauth_client_id="smtp-google-client",
        smtp_oauth_client_secret=SecretStr("smtp-google-secret"),
        smtp_oauth_refresh_token=SecretStr("smtp-google-refresh"),
        imap_enabled=True,
        imap_host="outlook.office365.com",
        imap_user="hr@company.example.invalid",
        imap_auth_mode="microsoft_oauth2",
        imap_oauth_client_id="imap-m365-client",
        imap_oauth_client_secret=SecretStr("imap-m365-secret"),
        imap_oauth_refresh_token=SecretStr("imap-m365-refresh"),
        imap_oauth_tenant_id=tenant,
    )
    checks = {r.name: r for r in preflight.run_preflight(settings, skip_live_deps=True)}
    assert checks["email_oauth"].status == "ok"
    assert checks["email_oauth"].code == "EMAIL_OAUTH_CONFIG_OK"

    redis = _FakeRedis()
    requests_seen: list[tuple[str, str]] = []

    def handler(req: httpx.Request) -> httpx.Response:
        body = req.content.decode("utf-8")
        requests_seen.append((str(req.url), body))
        if "googleapis.com" in str(req.url):
            return httpx.Response(200, json={"access_token": "GOOGLE_SMTP_TOK", "expires_in": 3600})
        return httpx.Response(200, json={"access_token": "M365_IMAP_TOK", "expires_in": 3600})

    transport = httpx.MockTransport(handler)
    smtp_tok = oauth2.get_access_token(
        "google_oauth2",
        "hr@company.example.invalid",
        settings,
        channel="smtp",
        transport=transport,
        redis_client=redis,
    )
    imap_tok = oauth2.get_access_token(
        "microsoft_oauth2",
        "hr@company.example.invalid",
        settings,
        channel="imap",
        transport=transport,
        redis_client=redis,
    )
    assert smtp_tok == "GOOGLE_SMTP_TOK"
    assert imap_tok == "M365_IMAP_TOK"
    # Distinct sealed Redis keys even for the identical mailbox address.
    assert len(redis.store) == 2
    assert requests_seen[0][0] == oauth2.GOOGLE_TOKEN_URL
    assert "client_id=smtp-google-client" in requests_seen[0][1]
    assert requests_seen[1][0] == f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
    assert "client_id=imap-m365-client" in requests_seen[1][1]
    # Dedicated IMAP Microsoft 365 scope requests IMAP only (least privilege, no SMTP.Send).
    assert "IMAP.AccessAsUser.All" in requests_seen[1][1]
    assert "SMTP.Send" not in requests_seen[1][1]

    # Placeholder secret on IMAP channel fails preflight cleanly.
    bad_imap = settings.model_copy(update={"imap_oauth_client_secret": SecretStr("THAY-BANG-imap")})
    bad_checks = {r.name: r for r in preflight.run_preflight(bad_imap, skip_live_deps=True)}
    assert bad_checks["email_oauth"].status == "fail"
    assert bad_checks["email_oauth"].code == "EMAIL_OAUTH_CREDENTIALS_MISSING"

    # Invalid dedicated tenant is rejected by Settings validator.
    with pytest.raises(ValidationError):
        Settings(
            **(settings.model_dump(mode="python") | {"imap_oauth_tenant_id": "../evil.invalid"})
        )


def test_smtp_and_imap_verify_connection_are_read_only(monkeypatch: pytest.MonkeyPatch):
    smtp_events: list[str] = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=10):
            smtp_events.append(f"connect:{host}:{port}:{timeout}")

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def starttls(self, **_kwargs):
            smtp_events.append("starttls")

        def login(self, user, _password):
            smtp_events.append(f"login:{user}")

        def noop(self):
            smtp_events.append("noop")
            return 250, b"OK"

        def send_message(self, *_args, **_kwargs):
            raise AssertionError("verify_connection must never send mail")

    monkeypatch.setattr(smtplib, "SMTP", FakeSMTP)
    smtp.verify_connection(
        Settings(
            smtp_host="smtp.example.invalid",
            smtp_port=587,
            smtp_tls=True,
            smtp_user="hr@example.invalid",
            smtp_password=SecretStr("synthetic-pass"),
        )
    )
    assert smtp_events == [
        "connect:smtp.example.invalid:587:10",
        "starttls",
        "login:hr@example.invalid",
        "noop",
    ]

    imap_events: list[tuple[str, object]] = []

    class FakeIMAP:
        def __init__(self, host, **_kwargs):
            imap_events.append(("connect", host))

        def __enter__(self):
            return self

        def __exit__(self, *_args):
            pass

        def login(self, user, _password):
            imap_events.append(("login", user))
            return "OK", [b"logged in"]

        def select(self, folder, readonly=False):
            imap_events.append(("select", (folder, readonly)))
            return "OK", [b"0"]

        def uid(self, *_args, **_kwargs):
            raise AssertionError("verify_connection must never read or mutate messages")

    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeIMAP)
    inbound.verify_connection(
        Settings(
            imap_enabled=True,
            imap_host="imap.example.invalid",
            imap_user="cv@example.invalid",
            imap_password=SecretStr("synthetic-pass"),
            imap_folder="INBOX",
        )
    )
    assert imap_events == [
        ("connect", "imap.example.invalid"),
        ("login", "cv@example.invalid"),
        ("select", ('"INBOX"', True)),
    ]
