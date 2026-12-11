import base64
import hashlib
import hmac
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings
from app.core.errors import AppError
from app.models.users import User

ACCESS_SECONDS = 30 * 60
REFRESH_SECONDS = 7 * 24 * 60 * 60
MAX_SESSION_SECONDS = 30 * 24 * 60 * 60
RESET_TOKEN_SECONDS = 30 * 60
RESET_TOKEN_COOLDOWN_SECONDS = 60
AUTH_RECORD_RETENTION_DAYS = 30
password_hasher = PasswordHasher()
# Equal-cost verification for missing accounts; the value is random and never usable for login.
_dummy_hash = password_hasher.hash(secrets.token_urlsafe(32))


def utcnow() -> datetime:
    return datetime.now(UTC)


def hash_password(password: str) -> str:
    return password_hasher.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    try:
        valid = password_hasher.verify(password_hash or _dummy_hash, password)
        return valid and password_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def unauthorized() -> AppError:
    return AppError("UNAUTHORIZED", "Vui lòng đăng nhập lại.", 401)


def csrf_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def new_csrf(settings: Settings) -> str:
    nonce = secrets.token_urlsafe(32)
    signature = hmac.new(
        settings.secret_key.get_secret_value().encode(),
        ("csrf:" + nonce).encode(),
        hashlib.sha256,
    ).hexdigest()
    return nonce + "." + signature


def validate_csrf(cookie: str | None, header: str | None, settings: Settings) -> None:
    valid = False
    if (
        cookie
        and header
        and len(cookie) <= 256
        and cookie.isascii()
        and header.isascii()
        and hmac.compare_digest(cookie, header)
    ):
        nonce, _, signature = cookie.partition(".")
        expected = hmac.new(
            settings.secret_key.get_secret_value().encode(),
            ("csrf:" + nonce).encode(),
            hashlib.sha256,
        ).hexdigest()
        valid = bool(nonce) and hmac.compare_digest(signature, expected)
    if not valid:
        raise AppError("CSRF_INVALID", "Vui lòng tải lại trang rồi thử lại.", 403)


def reset_token_digest(raw_token: str, settings: Settings) -> str:
    return hmac.new(
        settings.secret_key.get_secret_value().encode(),
        ("password-reset:" + raw_token).encode(),
        hashlib.sha256,
    ).hexdigest()


def new_reset_token(settings: Settings) -> tuple[str, str]:
    raw_token = secrets.token_urlsafe(32)
    return raw_token, reset_token_digest(raw_token, settings)


def _scoped_cipher_keys(
    enc_domain: bytes, mac_domain: bytes, settings: Settings
) -> tuple[bytes, bytes]:
    master = settings.secret_key.get_secret_value().encode("utf-8")
    enc_key = hmac.new(master, enc_domain, hashlib.sha256).digest()
    mac_key = hmac.new(master, mac_domain, hashlib.sha256).digest()
    return enc_key, mac_key


def _hmac_ctr_stream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = bytearray()
    counter = 0
    while len(blocks) < length:
        blocks.extend(
            hmac.new(enc_key, nonce + counter.to_bytes(4, "big"), hashlib.sha256).digest()
        )
        counter += 1
    return bytes(blocks[:length])


def _resolve_scoped_domains(
    purpose: str, enc_domain: bytes | None, mac_domain: bytes | None
) -> tuple[bytes, bytes, bool]:
    if not purpose or not purpose.isascii():
        raise ValueError("Scoped secret purpose must be non-empty ASCII")
    if (enc_domain is None) != (mac_domain is None):
        raise ValueError("enc_domain and mac_domain must be supplied together")
    legacy = enc_domain is not None and mac_domain is not None
    resolved_enc = enc_domain if enc_domain is not None else f"{purpose}:enc-v1".encode("ascii")
    resolved_mac = mac_domain if mac_domain is not None else f"{purpose}:mac-v1".encode("ascii")
    if not resolved_enc or not resolved_mac or resolved_enc == resolved_mac:
        raise ValueError("enc_domain and mac_domain must be distinct and non-empty")
    return resolved_enc, resolved_mac, legacy


def _mac_input(aad_bytes: bytes, nonce: bytes, ciphertext: bytes, *, legacy: bool) -> bytes:
    if legacy:
        return b"v1:" + aad_bytes + b":" + nonce + ciphertext
    return b"v2:" + len(aad_bytes).to_bytes(4, "big") + aad_bytes + nonce + ciphertext


def seal_scoped_secret(
    purpose: str,
    aad: str,
    plaintext: str,
    settings: Settings,
    *,
    enc_domain: bytes | None = None,
    mac_domain: bytes | None = None,
) -> str:
    """Authenticate-encrypt a non-empty UTF-8 secret (HMAC-SHA256-CTR + Encrypt-then-MAC)."""
    if not plaintext:
        raise ValueError("Scoped secret plaintext must be non-empty")
    resolved_enc, resolved_mac, legacy = _resolve_scoped_domains(purpose, enc_domain, mac_domain)
    enc_key, mac_key = _scoped_cipher_keys(resolved_enc, resolved_mac, settings)
    nonce = secrets.token_bytes(16)
    raw = plaintext.encode("utf-8")
    stream = _hmac_ctr_stream(enc_key, nonce, len(raw))
    ciphertext = bytes(a ^ b for a, b in zip(raw, stream, strict=True))
    aad_bytes = aad.encode("ascii")
    tag = hmac.new(
        mac_key, _mac_input(aad_bytes, nonce, ciphertext, legacy=legacy), hashlib.sha256
    ).digest()
    return base64.urlsafe_b64encode(nonce + tag + ciphertext).decode("ascii")


def open_scoped_secret(
    purpose: str,
    aad: str,
    sealed: str,
    settings: Settings,
    *,
    enc_domain: bytes | None = None,
    mac_domain: bytes | None = None,
) -> str | None:
    """Verify MAC and decrypt a sealed secret; returns None on any tampering or mismatch."""
    try:
        resolved_enc, resolved_mac, legacy = _resolve_scoped_domains(
            purpose, enc_domain, mac_domain
        )
        aad_bytes = aad.encode("ascii")
        blob = base64.urlsafe_b64decode(sealed.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        return None
    if len(blob) <= 48:
        return None
    nonce, tag, ciphertext = blob[:16], blob[16:48], blob[48:]
    enc_key, mac_key = _scoped_cipher_keys(resolved_enc, resolved_mac, settings)
    expected = hmac.new(
        mac_key, _mac_input(aad_bytes, nonce, ciphertext, legacy=legacy), hashlib.sha256
    ).digest()
    if not hmac.compare_digest(tag, expected):
        return None
    stream = _hmac_ctr_stream(enc_key, nonce, len(ciphertext))
    try:
        return bytes(a ^ b for a, b in zip(ciphertext, stream, strict=True)).decode("utf-8")
    except UnicodeDecodeError:
        return None


def seal_reset_token(token_id: UUID, raw_token: str, settings: Settings) -> str:
    """Authenticate-encrypt a one-time reset token (HMAC-SHA256-CTR + Encrypt-then-MAC)."""
    return seal_scoped_secret(
        "hr-ats:pwreset",
        str(token_id),
        raw_token,
        settings,
        enc_domain=b"hr-ats:pwreset-enc-v1",
        mac_domain=b"hr-ats:pwreset-mac-v1",
    )


def open_reset_token(token_id: UUID, sealed: str, settings: Settings) -> str | None:
    """Verify MAC and decrypt a sealed reset token; returns None on any tampering/mismatch."""
    return open_scoped_secret(
        "hr-ats:pwreset",
        str(token_id),
        sealed,
        settings,
        enc_domain=b"hr-ats:pwreset-enc-v1",
        mac_domain=b"hr-ats:pwreset-mac-v1",
    )


def summarize_user_agent(user_agent: str | None) -> str:
    if not user_agent:
        return "Thiết bị không rõ"
    ua = user_agent[:512].lower()
    if "edg/" in ua or "edge/" in ua:
        browser = "Edge"
    elif "opr/" in ua or "opera" in ua:
        browser = "Opera"
    elif "firefox/" in ua:
        browser = "Firefox"
    elif "chrome/" in ua or "crios/" in ua:
        browser = "Chrome"
    elif "safari/" in ua:
        browser = "Safari"
    else:
        browser = "Trình duyệt"

    if "iphone" in ua or "ipad" in ua:
        os_name = "iOS"
    elif "android" in ua:
        os_name = "Android"
    elif "windows" in ua:
        os_name = "Windows"
    elif "mac os x" in ua or "macintosh" in ua:
        os_name = "macOS"
    elif "linux" in ua:
        os_name = "Linux"
    else:
        os_name = "Thiết bị khác"
    return f"{browser} · {os_name}"[:120]


def encode_token(
    user: User,
    kind: str,
    csrf: str,
    settings: Settings,
    *,
    auth_version: int | None = None,
    session_id: UUID | None = None,
    session_version: int = 0,
) -> str:
    now = utcnow()
    lifetime = ACCESS_SECONDS if kind == "access" else REFRESH_SECONDS
    return jwt.encode(
        {
            "sub": str(user.id),
            "type": kind,
            "ver": user.auth_version if auth_version is None else auth_version,
            "sid": str(session_id or uuid4()),
            "sver": session_version,
            "csrf": csrf_digest(csrf),
            "iat": now,
            "exp": now + timedelta(seconds=lifetime),
            "iss": "hr-ats",
            "aud": "hr-ats-web",
            "jti": secrets.token_urlsafe(24),
        },
        settings.secret_key.get_secret_value(),
        algorithm="HS256",
    )


def decode_token(token: str | None, kind: str, settings: Settings) -> dict[str, Any]:
    if not token:
        raise unauthorized()
    try:
        payload = jwt.decode(
            token,
            settings.secret_key.get_secret_value(),
            algorithms=["HS256"],
            issuer="hr-ats",
            audience="hr-ats-web",
            options={"require": ["sub", "type", "ver", "sid", "sver", "csrf", "iat", "exp", "jti"]},
        )
        UUID(payload["sub"])
        UUID(payload["sid"])
        if (
            payload["type"] != kind
            or type(payload["ver"]) is not int
            or type(payload["sver"]) is not int
            or not isinstance(payload["csrf"], str)
        ):
            raise ValueError
        return payload
    except (jwt.PyJWTError, ValueError, TypeError, AttributeError):
        raise unauthorized() from None
