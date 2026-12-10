from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response
from redis import Redis

from app.api.dependencies import DB, Config, CurrentUser
from app.core.redis import get_redis
from app.schemas.operations import OperationsStatusResponse
from app.services import operations

router = APIRouter(prefix="/settings/operations", tags=["operations"])


@router.get("", response_model=OperationsStatusResponse)
def get_operations(
    response: Response,
    session: DB,
    actor: CurrentUser,
    settings: Config,
    redis_client: Annotated[Redis, Depends(get_redis)],
    days: Annotated[int, Query(ge=1, le=90)] = 30,
) -> OperationsStatusResponse:
    response.headers["Cache-Control"] = "no-store"
    return operations.get_operations_status(session, redis_client, actor, settings, days=days)
