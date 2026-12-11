from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core import security
from app.core.errors import AppError
from app.core.permissions import authorize
from app.core.security import hash_password
from app.models.users import PasswordResetToken, User, UserRole, UserSession
from app.schemas.users import (
    AdminResetPasswordInput,
    UserCreate,
    UserList,
    UserPatch,
    UserResponse,
)
from app.services.audit import record_audit


def list_users(session: Session, actor: User, page: int, page_size: int) -> UserList:
    authorize(actor, "users.manage")
    users = session.scalars(
        select(User)
        .order_by(User.created_at, User.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    total = session.scalar(select(func.count()).select_from(User)) or 0
    return UserList(items=[UserResponse.model_validate(user) for user in users], total=total)


def create_user(session: Session, actor: User | None, data: UserCreate) -> User:
    # actor=None is reserved for the local administrator bootstrap CLI, never an API input.
    if actor is not None:
        authorize(actor, "users.manage")
    user = User(
        email=data.email,
        full_name=data.full_name,
        role=data.role,
        password_hash=hash_password(data.password.get_secret_value()),
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise AppError("EMAIL_EXISTS", "Email này đã có tài khoản.", 409) from None
    session.refresh(user)
    return user


def update_user(
    session: Session,
    actor: User,
    user_id: UUID,
    data: UserPatch,
    *,
    ip_address: str | None = None,
) -> User:
    authorize(actor, "users.manage")
    if actor.id == user_id and (data.is_active is False or data.role not in {None, UserRole.admin}):
        raise AppError("SELF_LOCKOUT", "Không thể tự khoá hoặc bỏ quyền quản trị của bạn.", 409)
    user = session.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise AppError("NOT_FOUND", "Không tìm thấy người dùng.", 404)
    changes = data.model_dump(exclude_unset=True)
    changed_fields = sorted(key for key, value in changes.items() if getattr(user, key) != value)
    if changed_fields:
        now = security.utcnow()
        for key, value in changes.items():
            setattr(user, key, value)
        user.auth_version += 1
        session.execute(
            update(UserSession)
            .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        if user.is_active is False:
            session.execute(
                update(PasswordResetToken)
                .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
                .values(used_at=now)
            )
        record_audit(
            session,
            actor_id=actor.id,
            action="user.updated",
            entity="user",
            entity_id=user.id,
            ip=ip_address,
            details={"fields": changed_fields},
        )
    session.commit()
    return user


def reset_user_password(
    session: Session,
    actor: User,
    user_id: UUID,
    data: AdminResetPasswordInput,
    *,
    ip_address: str | None = None,
) -> None:
    authorize(actor, "users.manage")
    if actor.id == user_id:
        raise AppError(
            "SELF_PASSWORD_RESET",
            "Hãy dùng chức năng đổi mật khẩu cho tài khoản của chính bạn.",
            409,
        )
    user = session.scalar(select(User).where(User.id == user_id).with_for_update())
    if user is None:
        raise AppError("NOT_FOUND", "Không tìm thấy người dùng.", 404)
    now = security.utcnow()
    user.password_hash = hash_password(data.new_password.get_secret_value())
    user.failed_login_attempts = 0
    user.locked_until = None
    user.auth_version += 1
    session.execute(
        update(UserSession)
        .where(UserSession.user_id == user.id, UserSession.revoked_at.is_(None))
        .values(revoked_at=now)
    )
    session.execute(
        update(PasswordResetToken)
        .where(PasswordResetToken.user_id == user.id, PasswordResetToken.used_at.is_(None))
        .values(used_at=now)
    )
    record_audit(
        session,
        actor_id=actor.id,
        action="user.password_reset",
        entity="user",
        entity_id=user.id,
        ip=ip_address,
    )
    session.commit()
