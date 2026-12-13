"""OAuth2 (XOAUTH2) access token helper for Gmail / Google Workspace and Microsoft 365.

Tokens are exchanged strictly against pinned provider endpoints with redirects disabled
and cached in Redis sealed with Encrypt-then-MAC (`hr-ats:email-oauth`). Secrets,
refresh tokens, access tokens, and raw upstream error bodies are never logged or raised.
"""

import hashlib
import json
import logging
from dataclasses import dataclass
from time import monotonic
from typing import Any, Literal

import httpx
from redis import Redis

from app.core.config import MICROSOFT_TENANT_PATTERN, Settings
from app.core.security import open_scoped_secret, seal_scoped_secret

logger = logging.getLogger(__name__)

OAuth2Provider = Literal["google_oauth2", "microsoft_oauth2"]
OAuthChannel = Literal["smtp", "imap"]
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
MICROSOFT_SCOPE = (
    "https://outlook.office365.com/SMTP.Send "
    "https://outlook.office365.com/IMAP.AccessAsUser.All "
    "offline_access"
)
MICROSOFT_SMTP_SCOPE = "https://outlook.office365.com/SMTP.Send offline_access"
MICROSOFT_IMAP_SCOPE = "https://outlook.office365.com/IMAP.AccessAsUser.All offline_access"
SEAL_PURPOSE = "hr-ats:email-oauth"
TOKEN_TIMEOUT_SECONDS = 10.0
MAX_TOKEN_RESPONSE_BYTES = 65_536
MIN_CACHE_TTL_SECONDS = 30
MAX_CACHE_TTL_SECONDS = 3300
MAX_ACCESS_TOKEN_LENGTH = 8192
_FORBIDDEN_CHARS = frozenset({"\r", "\n", "\x00", "\x01"})


class OAuth2TokenError(RuntimeError):
    """Sanitized OAuth2 token failure without credentials or provider bodies."""


def _has_forbidden_chars(value: str) -> bool:
    return any(ch in _FORBIDDEN_CHARS for ch in value)


@dataclass(frozen=True)
class ResolvedOAuthConfig:
    client_id: str
    client_secret: str
    refresh_token: str
    tenant_id: str
    dedicated: bool


def resolve_oauth_config(
    settings: Settings, channel: OAuthChannel | None = None
) -> ResolvedOAuthConfig:
    if channel == "smtp":
        cid = settings.smtp_oauth_client_id.strip()
        csec = settings.smtp_oauth_client_secret.get_secret_value().strip()
        rtok = settings.smtp_oauth_refresh_token.get_secret_value().strip()
        tid = settings.smtp_oauth_tenant_id.strip()
        if any((cid, csec, rtok, tid)):
            return ResolvedOAuthConfig(
                client_id=cid,
                client_secret=csec,
                refresh_token=rtok,
                tenant_id=tid or "common",
                dedicated=True,
            )
    elif channel == "imap":
        cid = settings.imap_oauth_client_id.strip()
        csec = settings.imap_oauth_client_secret.get_secret_value().strip()
        rtok = settings.imap_oauth_refresh_token.get_secret_value().strip()
        tid = settings.imap_oauth_tenant_id.strip()
        if any((cid, csec, rtok, tid)):
            return ResolvedOAuthConfig(
                client_id=cid,
                client_secret=csec,
                refresh_token=rtok,
                tenant_id=tid or "common",
                dedicated=True,
            )
    return ResolvedOAuthConfig(
        client_id=settings.email_oauth_client_id.strip(),
        client_secret=settings.email_oauth_client_secret.get_secret_value().strip(),
        refresh_token=settings.email_oauth_refresh_token.get_secret_value().strip(),
        tenant_id=settings.email_oauth_tenant_id.strip(),
        dedicated=False,
    )


def oauth_configured(settings: Settings, user: str, *, channel: OAuthChannel | None = None) -> bool:
    cfg = resolve_oauth_config(settings, channel)
    return all((user.strip(), cfg.client_id, cfg.client_secret, cfg.refresh_token))


def token_endpoint(provider: OAuth2Provider, tenant_id: str) -> str:
    if provider == "google_oauth2":
        return GOOGLE_TOKEN_URL
    tenant = tenant_id.strip()
    if not MICROSOFT_TENANT_PATTERN.fullmatch(tenant):
        raise OAuth2TokenError("EMAIL_OAUTH_INVALID_TENANT")
    return f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"


def cache_key_and_aad(
    provider: OAuth2Provider,
    tenant_id: str,
    client_id: str,
    user: str,
    *,
    scope_tag: str = "shared",
) -> tuple[str, str]:
    normalized_tenant = tenant_id.strip().lower() if provider == "microsoft_oauth2" else ""
    raw_id = (
        f"{provider}\x00{scope_tag}\x00{normalized_tenant}\x00"
        f"{client_id.strip()}\x00{user.strip().lower()}"
    )
    fingerprint = hashlib.sha256(raw_id.encode()).hexdigest()
    return f"hr_ats:email_oauth:{fingerprint}", fingerprint


def build_xoauth2_string(user: str, access_token: str) -> str:
    if (
        not user
        or not access_token
        or len(access_token) > MAX_ACCESS_TOKEN_LENGTH
        or _has_forbidden_chars(user)
        or _has_forbidden_chars(access_token)
    ):
        raise OAuth2TokenError("EMAIL_OAUTH_INVALID_INPUT")
    return f"user={user}\x01auth=Bearer {access_token}\x01\x01"


def _read_cached(key: str, aad: str, settings: Settings, redis_client: Any | None) -> str | None:
    try:
        if redis_client is not None:
            raw = redis_client.get(key)
        else:
            with Redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            ) as client:
                raw = client.get(key)
    except Exception:
        logger.warning("Unable to read cached email OAuth2 token from Redis")
        return None
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("ascii")
        except UnicodeDecodeError:
            return None
    if not isinstance(raw, str) or not raw:
        return None
    token = open_scoped_secret(SEAL_PURPOSE, aad, raw, settings)
    if not token or len(token) > MAX_ACCESS_TOKEN_LENGTH or _has_forbidden_chars(token):
        return None
    return token


def _write_cached(
    key: str, aad: str, access_token: str, ttl: int, settings: Settings, redis_client: Any | None
) -> None:
    sealed = seal_scoped_secret(SEAL_PURPOSE, aad, access_token, settings)
    try:
        if redis_client is not None:
            redis_client.set(key, sealed, ex=ttl)
        else:
            with Redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            ) as client:
                client.set(key, sealed, ex=ttl)
    except Exception:
        logger.warning("Unable to store cached email OAuth2 token in Redis")


def get_access_token(
    provider: OAuth2Provider,
    user: str,
    settings: Settings,
    *,
    channel: OAuthChannel | None = None,
    force_refresh: bool = False,
    transport: httpx.BaseTransport | None = None,
    redis_client: Any | None = None,
) -> str:
    clean_user = user.strip()
    cfg = resolve_oauth_config(settings, channel)
    if not all(
        (clean_user, cfg.client_id, cfg.client_secret, cfg.refresh_token)
    ) or _has_forbidden_chars(clean_user):
        raise OAuth2TokenError("EMAIL_OAUTH_NOT_CONFIGURED")
    url = token_endpoint(provider, cfg.tenant_id)
    scope_tag = channel if (channel is not None and cfg.dedicated) else "shared"
    key, aad = cache_key_and_aad(
        provider, cfg.tenant_id, cfg.client_id, clean_user, scope_tag=scope_tag
    )
    if not force_refresh:
        cached = _read_cached(key, aad, settings, redis_client)
        if cached is not None:
            return cached

    form: dict[str, str] = {
        "client_id": cfg.client_id,
        "client_secret": cfg.client_secret,
        "refresh_token": cfg.refresh_token,
        "grant_type": "refresh_token",
    }
    if provider == "microsoft_oauth2":
        if channel == "smtp" and cfg.dedicated:
            form["scope"] = MICROSOFT_SMTP_SCOPE
        elif channel == "imap" and cfg.dedicated:
            form["scope"] = MICROSOFT_IMAP_SCOPE
        else:
            form["scope"] = MICROSOFT_SCOPE

    deadline = monotonic() + TOKEN_TIMEOUT_SECONDS
    try:
        with httpx.Client(
            timeout=TOKEN_TIMEOUT_SECONDS,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            with client.stream(
                "POST",
                url,
                data=form,
                headers={"Accept": "application/json", "Accept-Encoding": "identity"},
            ) as response:
                if response.status_code != 200:
                    logger.warning(
                        "Email OAuth2 token endpoint rejected refresh",
                        extra={"provider": provider, "status": response.status_code},
                    )
                    raise OAuth2TokenError("EMAIL_OAUTH_FAILED")
                raw_body = bytearray()
                if response.is_stream_consumed:
                    if len(response.content) > MAX_TOKEN_RESPONSE_BYTES:
                        raise OAuth2TokenError("EMAIL_OAUTH_FAILED")
                    raw_body.extend(response.content)
                else:
                    for chunk in response.iter_raw():
                        if (
                            len(raw_body) + len(chunk) > MAX_TOKEN_RESPONSE_BYTES
                            or monotonic() > deadline
                        ):
                            raise OAuth2TokenError("EMAIL_OAUTH_FAILED")
                        raw_body.extend(chunk)
    except (httpx.HTTPError, httpx.StreamError):
        logger.warning("Email OAuth2 token endpoint request failed", extra={"provider": provider})
        raise OAuth2TokenError("EMAIL_OAUTH_FAILED") from None

    try:
        payload = json.loads(raw_body)
    except (ValueError, RecursionError):
        raise OAuth2TokenError("EMAIL_OAUTH_FAILED") from None

    access_token = payload.get("access_token") if isinstance(payload, dict) else None
    if (
        not isinstance(access_token, str)
        or not access_token
        or len(access_token) > MAX_ACCESS_TOKEN_LENGTH
        or _has_forbidden_chars(access_token)
    ):
        raise OAuth2TokenError("EMAIL_OAUTH_FAILED")

    raw_expires = payload.get("expires_in")
    expires_in = raw_expires if type(raw_expires) is int and raw_expires > 0 else 3600
    ttl = max(MIN_CACHE_TTL_SECONDS, min(expires_in - 60, MAX_CACHE_TTL_SECONDS))
    _write_cached(key, aad, access_token, ttl, settings, redis_client)
    return access_token
