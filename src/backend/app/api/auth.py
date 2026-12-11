import logging
from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from app.api.dependencies import CSRF, DB, Config, CurrentAuth, CurrentUser, client_ip
from app.api.rate_limits import (
    limit_change_password,
    limit_forgot_password,
    limit_login,
    limit_reset_password,
)
from app.core import security
from app.core.errors import AppError
from app.models.users import User
from app.schemas.users import (
    ChangePasswordInput,
    ForgotPasswordInput,
    ForgotPasswordResponse,
    LoginInput,
    ResetPasswordInput,
    RevokeOthersResponse,
    UserResponse,
    UserSessionList,
)
from app.services import auth
from app.workers.password_reset import (
    delete_sealed_reset_token,
    send_password_reset_email,
    store_sealed_reset_token,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth", tags=["auth"])
FORGOT_PASSWORD_MESSAGE = (
    "Nếu email tồn tại trong hệ thống, chúng tôi đã gửi hướng dẫn đặt lại mật khẩu."
)


def set_csrf(response: Response, csrf: str, settings: Config) -> None:
    response.set_cookie(
        "csrf_token",
        csrf,
        max_age=security.REFRESH_SECONDS,
        httponly=False,
        secure=settings.app_env == "prod",
        samesite="lax",
        path="/",
    )
    response.headers["Cache-Control"] = "no-store"


def set_session(
    response: Response,
    user: User,
    settings: Config,
    *,
    auth_version: int | None = None,
    session_id: UUID | None = None,
    session_version: int = 0,
) -> None:
    csrf = security.new_csrf(settings)
    for name, kind, seconds in (
        ("access_token", "access", security.ACCESS_SECONDS),
        ("refresh_token", "refresh", security.REFRESH_SECONDS),
    ):
        response.set_cookie(
            name,
            security.encode_token(
                user,
                kind,
                csrf,
                settings,
                auth_version=auth_version,
                session_id=session_id,
                session_version=session_version,
            ),
            max_age=seconds,
            httponly=True,
            secure=settings.app_env == "prod",
            samesite="lax",
            path="/",
        )
    set_csrf(response, csrf, settings)


def clear_session(response: Response, settings: Config) -> None:
    for name in ("access_token", "refresh_token", "csrf_token"):
        response.delete_cookie(
            name,
            path="/",
            secure=settings.app_env == "prod",
            samesite="lax",
            httponly=name != "csrf_token",
        )
    response.headers["Cache-Control"] = "no-store"


@router.get("/csrf", status_code=204)
def csrf_token(request: Request, response: Response, settings: Config) -> None:
    # Preserve a current session's token; bootstrapping another tab must not invalidate it.
    token = request.cookies.get("csrf_token")
    try:
        security.validate_csrf(token, token, settings)
    except AppError:
        token = security.new_csrf(settings)
    assert token is not None
    set_csrf(response, token, settings)


@router.post("/login", response_model=UserResponse, dependencies=[Depends(limit_login)])
def login(
    data: LoginInput,
    request: Request,
    response: Response,
    session: DB,
    settings: Config,
    csrf: CSRF,
) -> User:
    device = security.summarize_user_agent(request.headers.get("user-agent"))
    user, version, session_id, session_version = auth.login(
        session,
        data.email,
        data.password.get_secret_value(),
        device_label=device,
        ip_address=client_ip(request),
    )
    set_session(
        response,
        user,
        settings,
        auth_version=version,
        session_id=session_id,
        session_version=session_version,
    )
    return user


@router.post("/refresh", response_model=UserResponse)
def refresh(
    request: Request, response: Response, session: DB, settings: Config, csrf: CSRF
) -> User:
    device = security.summarize_user_agent(request.headers.get("user-agent"))
    user, version, session_id, session_version = auth.refresh_session(
        session,
        request.cookies.get("refresh_token"),
        settings,
        csrf=csrf,
        device_label=device,
        ip_address=client_ip(request),
    )
    set_session(
        response,
        user,
        settings,
        auth_version=version,
        session_id=session_id,
        session_version=session_version,
    )
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, session: DB, settings: Config, csrf: CSRF) -> None:
    # Logout also works when the short-lived access token has expired.
    auth.logout_session(session, request.cookies.get("refresh_token"), settings, csrf=csrf)
    clear_session(response, settings)


@router.post("/logout-all", status_code=204)
def logout_all(response: Response, session: DB, settings: Config, user: CurrentUser) -> None:
    auth.revoke(session, user)
    clear_session(response, settings)


@router.get("/me", response_model=UserResponse)
def me(response: Response, user: CurrentUser) -> User:
    response.headers["Cache-Control"] = "no-store"
    return user


@router.get("/sessions", response_model=UserSessionList)
def list_sessions(response: Response, session: DB, auth_ctx: CurrentAuth) -> UserSessionList:
    user, current_session_id = auth_ctx
    response.headers["Cache-Control"] = "no-store"
    return UserSessionList(items=auth.list_sessions(session, user, current_session_id))


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(
    session_id: UUID,
    response: Response,
    session: DB,
    settings: Config,
    auth_ctx: CurrentAuth,
) -> None:
    user, current_session_id = auth_ctx
    auth.revoke_session(session, user, session_id)
    if session_id == current_session_id:
        clear_session(response, settings)
    else:
        response.headers["Cache-Control"] = "no-store"


@router.post("/sessions/revoke-others", response_model=RevokeOthersResponse)
def revoke_other_sessions(
    response: Response, session: DB, auth_ctx: CurrentAuth
) -> RevokeOthersResponse:
    user, current_session_id = auth_ctx
    response.headers["Cache-Control"] = "no-store"
    revoked = auth.revoke_other_sessions(session, user, current_session_id)
    return RevokeOthersResponse(revoked_count=revoked)


@router.post(
    "/change-password",
    status_code=204,
    dependencies=[Depends(limit_change_password)],
)
def change_password(
    data: ChangePasswordInput,
    request: Request,
    response: Response,
    session: DB,
    settings: Config,
    user: CurrentUser,
) -> None:
    auth.change_password(
        session,
        user,
        data.current_password.get_secret_value(),
        data.new_password.get_secret_value(),
        ip_address=client_ip(request),
    )
    clear_session(response, settings)


@router.post(
    "/forgot-password",
    status_code=202,
    response_model=ForgotPasswordResponse,
    dependencies=[Depends(limit_forgot_password)],
)
def forgot_password(
    data: ForgotPasswordInput,
    request: Request,
    response: Response,
    session: DB,
    settings: Config,
    csrf: CSRF,
) -> ForgotPasswordResponse:
    response.headers["Cache-Control"] = "no-store"
    issued = auth.request_password_reset(
        session, data.email, settings, ip_address=client_ip(request)
    )
    if issued is not None:
        token_id, raw_token = issued
        try:
            store_sealed_reset_token(token_id, raw_token, settings)
            send_password_reset_email.apply_async(
                args=(str(token_id),),
                argsrepr="('[redacted]',)",
                queue="email",
            )
        except Exception:
            delete_sealed_reset_token(token_id, settings)
            # Never expose broker failure, raw token, or email existence to anonymous callers.
            logger.warning(
                "Password reset email enqueue failed",
                extra={"token_id": str(token_id)},
            )
    return ForgotPasswordResponse(message=FORGOT_PASSWORD_MESSAGE)


@router.post(
    "/reset-password",
    status_code=204,
    dependencies=[Depends(limit_reset_password)],
)
def reset_password(
    data: ResetPasswordInput,
    request: Request,
    response: Response,
    session: DB,
    settings: Config,
    csrf: CSRF,
) -> None:
    auth.complete_password_reset(
        session,
        data.token.get_secret_value(),
        data.new_password.get_secret_value(),
        settings,
        ip_address=client_ip(request),
    )
    clear_session(response, settings)
