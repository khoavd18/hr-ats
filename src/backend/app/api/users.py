from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Request, Response

from app.api.dependencies import DB, CurrentUser, client_ip
from app.schemas.users import (
    AdminResetPasswordInput,
    UserCreate,
    UserList,
    UserPatch,
    UserResponse,
)
from app.services import users

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=UserList)
def list_users(
    response: Response,
    session: DB,
    actor: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
) -> UserList:
    response.headers["Cache-Control"] = "no-store"
    return users.list_users(session, actor, page, page_size)


@router.post("", response_model=UserResponse, status_code=201)
def create_user(data: UserCreate, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return users.create_user(session, actor, data)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: UUID,
    data: UserPatch,
    request: Request,
    response: Response,
    session: DB,
    actor: CurrentUser,
):
    response.headers["Cache-Control"] = "no-store"
    return users.update_user(session, actor, user_id, data, ip_address=client_ip(request))


@router.post("/{user_id}/reset-password", status_code=204)
def reset_user_password(
    user_id: UUID,
    data: AdminResetPasswordInput,
    request: Request,
    response: Response,
    session: DB,
    actor: CurrentUser,
) -> None:
    users.reset_user_password(session, actor, user_id, data, ip_address=client_ip(request))
    response.headers["Cache-Control"] = "no-store"
