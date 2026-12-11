import hmac
from datetime import datetime, timedelta
from typing import Any
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import Settings
from app.core.errors import AppError
from app.models.users import PasswordResetToken, User, UserSession
from app.schemas.users import UserSessionResponse
from app.services.audit import record_audit

MAX_ACTIVE_SESSIONS = 10


def _revoke_all_user_sessions(session: Session, user_id: UUID, now) -> None:
    session.execute(
        update(UserSession)
        .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )


def _invalidate_user_reset_tokens(session: Session, user_id: UUID, now) -> None:
    session.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user_id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)
    )


def login(
    session: Session,
    email: str,
    password: str,
    *,
    device_label: str = "",
    ip_address: str | None = None,
) -> tuple[User, int, UUID, int]:
    user = session.scalar(select(User).where(User.email == email).with_for_update())
    now = security.utcnow()
    correct = security.verify_password(password, user.password_hash if user else None)
    if user is None or not user.is_active:
        raise AppError("INVALID_CREDENTIALS", "Email hoặc mật khẩu không đúng.", 401)
    if user.locked_until and user.locked_until > now:
        raise AppError("ACCOUNT_LOCKED", "Tài khoản tạm khoá. Vui lòng thử lại sau 15 phút.", 423)
    if user.locked_until:
        user.failed_login_attempts = 0
        user.locked_until = None
    if not correct:
        user.failed_login_attempts += 1
        locked = user.failed_login_attempts >= 5
        if locked:
            user.locked_until = now + timedelta(minutes=15)
            user.auth_version += 1
            _revoke_all_user_sessions(session, user.id, now)
        session.commit()  # Failed attempts must survive the error response.
        if locked:
            raise AppError(
                "ACCOUNT_LOCKED", "Tài khoản tạm khoá. Vui lòng thử lại sau 15 phút.", 423
            )
        raise AppError("INVALID_CREDENTIALS", "Email hoặc mật khẩu không đúng.", 401)
    if security.password_hasher.check_needs_rehash(user.password_hash):
        user.password_hash = security.hash_password(password)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now

    # Enforce per-user active session cap by evicting the oldest active sessions first.
    active_sessions = list(
        session.scalars(
            select(UserSession)
            .where(
                UserSession.user_id == user.id,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
            .order_by(UserSession.last_seen_at.asc(), UserSession.created_at.asc())
            .with_for_update()
        ).all()
    )
    overflow = len(active_sessions) - (MAX_ACTIVE_SESSIONS - 1)
    for stale in active_sessions[: max(0, overflow)]:
        stale.revoked_at = now

    user_session = UserSession(
        user_id=user.id,
        refresh_version=0,
        device_label=device_label[:120],
        ip_address=ip_address,
        created_at=now,
        last_seen_at=now,
        expires_at=now + timedelta(seconds=security.REFRESH_SECONDS),
    )
    session.add(user_session)
    session.flush()
    version = user.auth_version
    session_id = user_session.id
    session_version = user_session.refresh_version
    session.commit()
    return user, version, session_id, session_version


def authenticate(
    session: Session,
    token: str | None,
    kind: str,
    settings: Settings,
    *,
    csrf: str | None = None,
    lock: bool = False,
) -> tuple[User, dict[str, Any]]:
    claims = security.decode_token(token, kind, settings)
    now = security.utcnow()
    query = select(User).where(User.id == UUID(claims["sub"]))
    if lock:
        # Serialize session changes without blocking audit-log FK checks.
        # A CV download holds a Candidate lock before recording its audit row.
        query = query.with_for_update(key_share=True).execution_options(populate_existing=True)
    user = session.scalar(query)
    if (
        user is None
        or not user.is_active
        or user.auth_version != claims["ver"]
        or (user.locked_until is not None and user.locked_until > now)
    ):
        raise security.unauthorized()

    session_query = select(UserSession).where(
        UserSession.id == UUID(claims["sid"]),
        UserSession.user_id == user.id,
    )
    if lock:
        session_query = session_query.with_for_update().execution_options(populate_existing=True)
    user_session = session.scalar(session_query)
    if (
        user_session is None
        or user_session.revoked_at is not None
        or user_session.expires_at <= now
    ):
        raise security.unauthorized()
    if user_session.refresh_version != claims["sver"]:
        if kind == "refresh" and lock:
            # Refresh token replay detected: immediately revoke the compromised session.
            user_session.revoked_at = now
            session.commit()
        raise security.unauthorized()
    if csrf is not None and not hmac.compare_digest(claims["csrf"], security.csrf_digest(csrf)):
        raise AppError("CSRF_INVALID", "Vui lòng tải lại trang rồi thử lại.", 403)
    return user, claims


def refresh_session(
    session: Session,
    token: str | None,
    settings: Settings,
    *,
    csrf: str,
    device_label: str = "",
    ip_address: str | None = None,
) -> tuple[User, int, UUID, int]:
    user, claims = authenticate(session, token, "refresh", settings, csrf=csrf, lock=True)
    now = security.utcnow()
    user_session = session.scalar(
        select(UserSession)
        .where(UserSession.id == UUID(claims["sid"]), UserSession.user_id == user.id)
        .with_for_update()
    )
    if user_session is None or user_session.revoked_at is not None:
        raise security.unauthorized()
    absolute_expiry = user_session.created_at + timedelta(seconds=security.MAX_SESSION_SECONDS)
    if absolute_expiry <= now:
        user_session.revoked_at = now
        session.commit()
        raise security.unauthorized()
    user_session.refresh_version += 1
    user_session.last_seen_at = now
    user_session.expires_at = min(
        now + timedelta(seconds=security.REFRESH_SECONDS), absolute_expiry
    )
    if device_label:
        user_session.device_label = device_label[:120]
    if ip_address is not None:
        user_session.ip_address = ip_address
    auth_version = user.auth_version
    session_id = user_session.id
    session_version = user_session.refresh_version
    session.commit()
    return user, auth_version, session_id, session_version


def logout_session(session: Session, token: str | None, settings: Settings, *, csrf: str) -> None:
    user, claims = authenticate(session, token, "refresh", settings, csrf=csrf, lock=True)
    now = security.utcnow()
    user_session = session.scalar(
        select(UserSession)
        .where(UserSession.id == UUID(claims["sid"]), UserSession.user_id == user.id)
        .with_for_update()
    )
    if user_session is not None and user_session.revoked_at is None:
        user_session.revoked_at = now
        user_session.refresh_version += 1
    session.commit()


def list_sessions(
    session: Session, user: User, current_session_id: UUID
) -> list[UserSessionResponse]:
    now = security.utcnow()
    rows = session.scalars(
        select(UserSession)
        .where(
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
        .order_by(UserSession.last_seen_at.desc(), UserSession.created_at.desc())
    ).all()
    return [
        UserSessionResponse(
            id=row.id,
            device_label=row.device_label or "Thiết bị không rõ",
            ip_address=str(row.ip_address) if row.ip_address is not None else None,
            created_at=row.created_at,
            last_seen_at=row.last_seen_at,
            expires_at=row.expires_at,
            is_current=row.id == current_session_id,
        )
        for row in rows
    ]


def revoke_session(session: Session, user: User, session_id: UUID) -> None:
    now = security.utcnow()
    user_session = session.scalar(
        select(UserSession)
        .where(
            UserSession.id == session_id,
            UserSession.user_id == user.id,
            UserSession.revoked_at.is_(None),
            UserSession.expires_at > now,
        )
        .with_for_update()
    )
    if user_session is None:
        raise AppError("NOT_FOUND", "Không tìm thấy phiên đăng nhập.", 404)
    user_session.revoked_at = now
    user_session.refresh_version += 1
    session.commit()


def revoke_other_sessions(session: Session, user: User, current_session_id: UUID) -> int:
    now = security.utcnow()
    rows = list(
        session.scalars(
            select(UserSession)
            .where(
                UserSession.user_id == user.id,
                UserSession.id != current_session_id,
                UserSession.revoked_at.is_(None),
                UserSession.expires_at > now,
            )
            .with_for_update()
        ).all()
    )
    for row in rows:
        row.revoked_at = now
        row.refresh_version += 1
    session.commit()
    return len(rows)


def revoke(session: Session, user: User) -> int:
    now = security.utcnow()
    user.auth_version += 1
    _revoke_all_user_sessions(session, user.id, now)
    version = user.auth_version
    session.commit()
    return version


def change_password(
    session: Session,
    user: User,
    current_password: str,
    new_password: str,
    *,
    ip_address: str | None = None,
) -> None:
    if not security.verify_password(current_password, user.password_hash):
        raise AppError("INVALID_CREDENTIALS", "Mật khẩu hiện tại không đúng.", 400)
    now = security.utcnow()
    user.password_hash = security.hash_password(new_password)
    _invalidate_user_reset_tokens(session, user.id, now)
    record_audit(
        session,
        actor_id=user.id,
        action="auth.password_changed",
        entity="user",
        entity_id=user.id,
        ip=ip_address,
    )
    revoke(session, user)


def request_password_reset(
    session: Session,
    email: str,
    settings: Settings,
    *,
    ip_address: str | None = None,
) -> tuple[UUID, str] | None:
    raw_token, token_hash = security.new_reset_token(settings)
    user = session.scalar(select(User).where(User.email == email).with_for_update())
    if user is None or not user.is_active:
        return None
    now = security.utcnow()
    cooldown_cutoff = now - timedelta(seconds=security.RESET_TOKEN_COOLDOWN_SECONDS)
    recent_token = session.scalar(
        select(PasswordResetToken.id).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.used_at.is_(None),
            PasswordResetToken.expires_at > now,
            PasswordResetToken.created_at > cooldown_cutoff,
        )
    )
    if recent_token is not None:
        return None
    _invalidate_user_reset_tokens(session, user.id, now)
    token_row = PasswordResetToken(
        user_id=user.id,
        token_hash=token_hash,
        created_at=now,
        expires_at=now + timedelta(seconds=security.RESET_TOKEN_SECONDS),
        requested_ip=ip_address,
    )
    session.add(token_row)
    session.flush()
    record_audit(
        session,
        actor_id=None,
        action="auth.password_reset_requested",
        entity="user",
        entity_id=user.id,
        ip=ip_address,
    )
    token_id = token_row.id
    session.commit()
    return token_id, raw_token


def complete_password_reset(
    session: Session,
    raw_token: str,
    new_password: str,
    settings: Settings,
    *,
    ip_address: str | None = None,
) -> None:
    invalid = AppError(
        "INVALID_RESET_TOKEN", "Liên kết đặt lại mật khẩu không hợp lệ hoặc đã hết hạn.", 400
    )
    digest = security.reset_token_digest(raw_token, settings)
    user_id = session.scalar(
        select(PasswordResetToken.user_id).where(PasswordResetToken.token_hash == digest)
    )
    if user_id is None:
        raise invalid
    # Strict lock order: User before PasswordResetToken and UserSession.
    user = session.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None or not user.is_active:
        raise invalid
    token_row = session.scalar(
        select(PasswordResetToken)
        .where(
            PasswordResetToken.token_hash == digest,
            PasswordResetToken.user_id == user.id,
        )
        .with_for_update()
    )
    now = security.utcnow()
    if token_row is None or token_row.used_at is not None or token_row.expires_at <= now:
        raise invalid
    user.password_hash = security.hash_password(new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.auth_version += 1
    _invalidate_user_reset_tokens(session, user.id, now)
    _revoke_all_user_sessions(session, user.id, now)
    record_audit(
        session,
        actor_id=user.id,
        action="auth.password_reset_completed",
        entity="user",
        entity_id=user.id,
        ip=ip_address,
    )
    session.commit()


def purge_expired_auth_records(
    session: Session,
    *,
    now: datetime | None = None,
    retention_days: int = security.AUTH_RECORD_RETENTION_DAYS,
) -> tuple[int, int]:
    """Delete sessions and password-reset tokens expired/closed longer than retention_days."""
    from sqlalchemy import delete, or_

    cutoff = (now or security.utcnow()) - timedelta(days=retention_days)
    deleted_sessions = len(
        session.scalars(
            delete(UserSession)
            .where(
                or_(
                    UserSession.expires_at < cutoff,
                    UserSession.revoked_at.is_not(None) & (UserSession.revoked_at < cutoff),
                )
            )
            .returning(UserSession.id)
        ).all()
    )
    deleted_tokens = len(
        session.scalars(
            delete(PasswordResetToken)
            .where(
                or_(
                    PasswordResetToken.expires_at < cutoff,
                    PasswordResetToken.used_at.is_not(None) & (PasswordResetToken.used_at < cutoff),
                )
            )
            .returning(PasswordResetToken.id)
        ).all()
    )
    session.commit()
    return deleted_sessions, deleted_tokens
