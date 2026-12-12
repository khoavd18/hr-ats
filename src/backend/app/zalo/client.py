"""Zalo OA v4 OAuth and ZNS template delivery client (pinned HTTPS hosts, no PII in logs)."""

import hashlib
import json
import logging
import re
from collections.abc import Callable
from contextlib import AbstractContextManager
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import Any, Protocol

import httpx
from redis import Redis
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import open_scoped_secret, seal_scoped_secret
from app.models.integrations import IntegrationSecret

logger = logging.getLogger(__name__)

ZALO_OAUTH_URL = "https://oauth.zaloapp.com/v4/oa/access_token"
ZALO_ZNS_URL = "https://business.openapi.zalo.me/message/template"
SEAL_PURPOSE = "hr-ats:zalo-oauth"
HTTP_TIMEOUT_SECONDS = 15.0
MAX_RESPONSE_BYTES = 65_536
REFRESH_CACHE_TTL_SECONDS = 85 * 24 * 3600
ZALO_INVALID_ACCESS_TOKEN_ERROR = -124
_VN_PHONE_RE = re.compile(r"^84[1-9]\d{8}$", re.ASCII)
_PHONE_STRIP_RE = re.compile(r"[\s.\-()]+")


class ZaloClientError(RuntimeError):
    """Sanitized Zalo transport/API error containing only an uppercase ASCII error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


class SecretStore(Protocol):
    def read(self, key: str) -> str | None: ...

    def write(self, key: str, sealed_value: str, expires_at: datetime | None) -> None: ...


class DbSecretStore:
    """Short-lived PostgreSQL transaction store for durable sealed rotating refresh tokens."""

    def __init__(self, session_factory: Callable[[], AbstractContextManager[Session]]) -> None:
        self._session_factory = session_factory

    def read(self, key: str) -> str | None:
        try:
            with self._session_factory() as session:
                row = session.get(IntegrationSecret, key)
                if row is None:
                    return None
                if row.expires_at is not None and row.expires_at <= datetime.now(UTC):
                    return None
                return row.sealed_value
        except Exception:
            logger.warning("Unable to read durable sealed integration secret")
            return None

    def write(self, key: str, sealed_value: str, expires_at: datetime | None) -> None:
        now = datetime.now(UTC)
        try:
            with self._session_factory() as session:
                stmt = insert(IntegrationSecret).values(
                    key=key,
                    sealed_value=sealed_value,
                    expires_at=expires_at,
                    updated_at=now,
                )
                session.execute(
                    stmt.on_conflict_do_update(
                        index_elements=[IntegrationSecret.key],
                        set_={
                            "sealed_value": stmt.excluded.sealed_value,
                            "expires_at": stmt.excluded.expires_at,
                            "updated_at": stmt.excluded.updated_at,
                        },
                    )
                )
                session.commit()
        except Exception:
            logger.warning("Unable to persist durable sealed integration secret")


def _is_valid_ascii_secret(value: object) -> bool:
    return (
        isinstance(value, str)
        and 0 < len(value) <= 8192
        and value.isascii()
        and all(33 <= ord(ch) <= 126 for ch in value)
    )


def normalize_vn_phone(raw: str | None) -> str | None:
    if not isinstance(raw, str):
        return None
    cleaned = _PHONE_STRIP_RE.sub("", raw.strip())
    if cleaned.startswith("+84"):
        normalized = "84" + cleaned[3:]
    elif cleaned.startswith("0") and len(cleaned) == 10:
        normalized = "84" + cleaned[1:]
    else:
        normalized = cleaned
    if not _VN_PHONE_RE.fullmatch(normalized):
        return None
    return normalized


def _cache_keys(app_id: str, env_refresh: str) -> tuple[str, str, str]:
    # Include the configured bootstrap refresh token in the digest so re-bootstrapping
    # ZALO_OA_REFRESH_TOKEN in env cleanly supersedes stale persisted rotations.
    fingerprint = hashlib.sha256(f"{app_id.strip()}:{env_refresh.strip()}".encode()).hexdigest()
    return (
        f"hr_ats:zalo_oauth:access:{fingerprint}",
        f"hr_ats:zalo_oauth:refresh:{fingerprint}",
        fingerprint,
    )


def _redis_get(key: str, aad: str, settings: Settings, redis_client: Any | None) -> str | None:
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
        logger.warning("Unable to read sealed Zalo OAuth token from Redis")
        return None
    if isinstance(raw, bytes):
        try:
            raw = raw.decode("ascii")
        except UnicodeDecodeError:
            return None
    if not isinstance(raw, str) or not raw:
        return None
    opened = open_scoped_secret(SEAL_PURPOSE, aad, raw, settings)
    return opened if _is_valid_ascii_secret(opened) else None


def _redis_set(
    key: str, aad: str, value: str, ttl: int, settings: Settings, redis_client: Any | None
) -> None:
    sealed = seal_scoped_secret(SEAL_PURPOSE, aad, value, settings)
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
        logger.warning("Unable to write sealed Zalo OAuth token to Redis")


def _post_bounded_json(
    url: str,
    *,
    headers: dict[str, str],
    data: dict[str, str] | None = None,
    json_body: dict[str, Any] | None = None,
    transport: httpx.BaseTransport | None,
    network_error_code: str,
    http_error_prefix: str | None = None,
    invalid_response_code: str,
) -> dict[str, Any]:
    deadline = monotonic() + HTTP_TIMEOUT_SECONDS
    req_headers = {**headers, "Accept": "application/json", "Accept-Encoding": "identity"}
    try:
        with httpx.Client(
            timeout=HTTP_TIMEOUT_SECONDS,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            with client.stream(
                "POST", url, headers=req_headers, data=data, json=json_body
            ) as response:
                if response.status_code != 200:
                    code = (
                        f"{http_error_prefix}_{response.status_code}"
                        if http_error_prefix
                        else network_error_code
                    )
                    raise ZaloClientError(code)
                buf = bytearray()
                if response.is_stream_consumed:
                    if len(response.content) > MAX_RESPONSE_BYTES:
                        raise ZaloClientError(invalid_response_code)
                    buf.extend(response.content)
                else:
                    for chunk in response.iter_raw():
                        if len(buf) + len(chunk) > MAX_RESPONSE_BYTES or monotonic() > deadline:
                            raise ZaloClientError(invalid_response_code)
                        buf.extend(chunk)
    except (httpx.HTTPError, httpx.StreamError):
        raise ZaloClientError(network_error_code) from None
    try:
        parsed = json.loads(buf)
    except (ValueError, RecursionError):
        raise ZaloClientError(invalid_response_code) from None
    if not isinstance(parsed, dict):
        raise ZaloClientError(invalid_response_code)
    return parsed


def _parse_expires_in(raw: object) -> int:
    if isinstance(raw, bool):
        return 3600
    try:
        return int(raw)  # type: ignore[call-overload]
    except (TypeError, ValueError, OverflowError):
        return 3600


def get_oa_access_token(
    settings: Settings,
    *,
    force_refresh: bool = False,
    transport: httpx.BaseTransport | None = None,
    redis_client: Any | None = None,
    secret_store: SecretStore | None = None,
) -> str:
    app_id = settings.zalo_oa_app_id.strip()
    secret_key = settings.zalo_oa_secret_key.get_secret_value().strip()
    env_refresh = settings.zalo_oa_refresh_token.get_secret_value().strip()
    if (
        not _is_valid_ascii_secret(app_id)
        or not _is_valid_ascii_secret(secret_key)
        or not _is_valid_ascii_secret(env_refresh)
    ):
        raise ZaloClientError("ZALO_NOT_CONFIGURED")
    access_key, refresh_key, aad = _cache_keys(app_id, env_refresh)
    if not force_refresh:
        cached = _redis_get(access_key, f"access:{aad}", settings, redis_client)
        if cached:
            return cached
    refresh_token: str | None = None
    if secret_store is not None:
        sealed_db = secret_store.read(refresh_key)
        if sealed_db:
            opened = open_scoped_secret(SEAL_PURPOSE, f"refresh:{aad}", sealed_db, settings)
            if _is_valid_ascii_secret(opened):
                refresh_token = opened
    if not refresh_token:
        refresh_token = (
            _redis_get(refresh_key, f"refresh:{aad}", settings, redis_client) or env_refresh
        )
    try:
        payload = _post_bounded_json(
            ZALO_OAUTH_URL,
            headers={
                "secret_key": secret_key,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            data={
                "app_id": app_id,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            },
            transport=transport,
            network_error_code="ZALO_OAUTH_FAILED",
            invalid_response_code="ZALO_OAUTH_FAILED",
        )
    except ZaloClientError:
        logger.warning("Zalo OA OAuth token refresh failed")
        raise
    access_token = payload.get("access_token")
    if not _is_valid_ascii_secret(access_token):
        raise ZaloClientError("ZALO_OAUTH_FAILED")
    assert isinstance(access_token, str)
    ttl = max(60, min(_parse_expires_in(payload.get("expires_in")) - 120, 82800))
    _redis_set(access_key, f"access:{aad}", access_token, ttl, settings, redis_client)
    rotated_refresh = payload.get("refresh_token")
    if _is_valid_ascii_secret(rotated_refresh):
        assert isinstance(rotated_refresh, str)
        if secret_store is not None:
            sealed_refresh = seal_scoped_secret(
                SEAL_PURPOSE, f"refresh:{aad}", rotated_refresh, settings
            )
            secret_store.write(
                refresh_key,
                sealed_refresh,
                datetime.now(UTC) + timedelta(seconds=REFRESH_CACHE_TTL_SECONDS),
            )
        _redis_set(
            refresh_key,
            f"refresh:{aad}",
            rotated_refresh,
            REFRESH_CACHE_TTL_SECONDS,
            settings,
            redis_client,
        )
    return access_token


def send_template(
    settings: Settings,
    *,
    phone: str,
    template_id: str,
    template_data: dict[str, str],
    tracking_id: str,
    transport: httpx.BaseTransport | None = None,
    redis_client: Any | None = None,
    secret_store: SecretStore | None = None,
) -> str | None:
    normalized = normalize_vn_phone(phone)
    if normalized is None:
        raise ZaloClientError("INVALID_PHONE")
    payload: dict[str, Any] = {}
    for force_refresh in (False, True):
        token = get_oa_access_token(
            settings,
            force_refresh=force_refresh,
            transport=transport,
            redis_client=redis_client,
            secret_store=secret_store,
        )
        try:
            payload = _post_bounded_json(
                ZALO_ZNS_URL,
                headers={"access_token": token, "Content-Type": "application/json"},
                json_body={
                    "phone": normalized,
                    "template_id": template_id,
                    "template_data": template_data,
                    "tracking_id": tracking_id,
                },
                transport=transport,
                network_error_code="ZALO_NETWORK_ERROR",
                http_error_prefix="ZALO_HTTP",
                invalid_response_code="ZALO_INVALID_RESPONSE",
            )
        except ZaloClientError as exc:
            logger.warning(
                "Zalo ZNS send failed",
                extra={"tracking_id": tracking_id, "code": exc.code},
            )
            raise
        err_num = payload.get("error")
        if err_num == ZALO_INVALID_ACCESS_TOKEN_ERROR and not force_refresh:
            continue
        break
    if payload.get("error") != 0:
        err_num = payload.get("error")
        suffix = str(abs(err_num)) if type(err_num) is int else "UNKNOWN"
        raise ZaloClientError(f"ZALO_API_ERROR_{suffix}")
    data = payload.get("data")
    msg_id = data.get("msg_id") if isinstance(data, dict) else None
    if (
        isinstance(msg_id, str)
        and 0 < len(msg_id) <= 128
        and msg_id.isascii()
        and all(32 <= ord(ch) <= 126 for ch in msg_id)
    ):
        return msg_id
    return None
