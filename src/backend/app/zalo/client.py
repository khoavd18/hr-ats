"""Zalo OA v4 OAuth and ZNS template delivery client (pinned HTTPS hosts, no PII in logs)."""

import hashlib
import logging
import re
from typing import Any

import httpx
from redis import Redis

from app.core.config import Settings
from app.core.security import open_scoped_secret, seal_scoped_secret

logger = logging.getLogger(__name__)

ZALO_OAUTH_URL = "https://oauth.zaloapp.com/v4/oa/access_token"
ZALO_ZNS_URL = "https://business.openapi.zalo.me/message/template"
SEAL_PURPOSE = "hr-ats:zalo-oauth"
HTTP_TIMEOUT_SECONDS = 15.0
REFRESH_CACHE_TTL_SECONDS = 85 * 24 * 3600
_VN_PHONE_RE = re.compile(r"^84[1-9]\d{8}$", re.ASCII)
_PHONE_STRIP_RE = re.compile(r"[\s.\-()]+")


class ZaloClientError(RuntimeError):
    """Sanitized Zalo transport/API error containing only an uppercase ASCII error code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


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


def _cache_keys(app_id: str) -> tuple[str, str, str]:
    fingerprint = hashlib.sha256(app_id.strip().encode()).hexdigest()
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
    return open_scoped_secret(SEAL_PURPOSE, aad, raw, settings)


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


def get_oa_access_token(
    settings: Settings,
    *,
    force_refresh: bool = False,
    transport: httpx.BaseTransport | None = None,
    redis_client: Any | None = None,
) -> str:
    app_id = settings.zalo_oa_app_id.strip()
    secret_key = settings.zalo_oa_secret_key.get_secret_value().strip()
    env_refresh = settings.zalo_oa_refresh_token.get_secret_value().strip()
    if not all((app_id, secret_key, env_refresh)):
        raise ZaloClientError("ZALO_NOT_CONFIGURED")
    access_key, refresh_key, aad = _cache_keys(app_id)
    if not force_refresh:
        cached = _redis_get(access_key, f"access:{aad}", settings, redis_client)
        if cached:
            return cached
    refresh_token = _redis_get(refresh_key, f"refresh:{aad}", settings, redis_client) or env_refresh
    try:
        with httpx.Client(
            timeout=HTTP_TIMEOUT_SECONDS,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            response = client.post(
                ZALO_OAUTH_URL,
                headers={
                    "secret_key": secret_key,
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "application/json",
                },
                data={
                    "app_id": app_id,
                    "refresh_token": refresh_token,
                    "grant_type": "refresh_token",
                },
            )
    except httpx.HTTPError:
        logger.warning("Zalo OA OAuth token request failed")
        raise ZaloClientError("ZALO_OAUTH_FAILED") from None
    if response.status_code != 200:
        logger.warning("Zalo OA OAuth token rejected", extra={"status": response.status_code})
        raise ZaloClientError("ZALO_OAUTH_FAILED")
    try:
        payload = response.json()
    except ValueError:
        raise ZaloClientError("ZALO_OAUTH_FAILED") from None
    access_token = payload.get("access_token") if isinstance(payload, dict) else None
    if not isinstance(access_token, str) or not access_token or len(access_token) > 8192:
        raise ZaloClientError("ZALO_OAUTH_FAILED")
    raw_expires = payload.get("expires_in")
    try:
        expires_in = int(raw_expires)
    except (TypeError, ValueError):
        expires_in = 3600
    ttl = max(60, min(expires_in - 120, 82800))
    _redis_set(access_key, f"access:{aad}", access_token, ttl, settings, redis_client)
    rotated_refresh = payload.get("refresh_token")
    if isinstance(rotated_refresh, str) and rotated_refresh and len(rotated_refresh) <= 8192:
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
) -> str | None:
    normalized = normalize_vn_phone(phone)
    if normalized is None:
        raise ZaloClientError("INVALID_PHONE")
    token = get_oa_access_token(settings, transport=transport, redis_client=redis_client)
    try:
        with httpx.Client(
            timeout=HTTP_TIMEOUT_SECONDS,
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        ) as client:
            response = client.post(
                ZALO_ZNS_URL,
                headers={
                    "access_token": token,
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                },
                json={
                    "phone": normalized,
                    "template_id": template_id,
                    "template_data": template_data,
                    "tracking_id": tracking_id,
                },
            )
    except httpx.HTTPError:
        logger.warning("Zalo ZNS send request failed", extra={"tracking_id": tracking_id})
        raise ZaloClientError("ZALO_NETWORK_ERROR") from None
    if response.status_code != 200:
        logger.warning(
            "Zalo ZNS HTTP error",
            extra={"tracking_id": tracking_id, "status": response.status_code},
        )
        raise ZaloClientError(f"ZALO_HTTP_{response.status_code}")
    try:
        payload = response.json()
    except ValueError:
        raise ZaloClientError("ZALO_INVALID_RESPONSE") from None
    if not isinstance(payload, dict) or payload.get("error") != 0:
        err_num = payload.get("error") if isinstance(payload, dict) else None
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
