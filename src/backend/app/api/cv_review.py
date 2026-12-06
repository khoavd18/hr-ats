from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.api.dependencies import DB, CurrentUser
from app.schemas.cv_review import (
    IdentityCheck,
    ReviewAccepted,
    ReviewDetail,
    ReviewList,
    ReviewReason,
    ReviewRetry,
    ReviewText,
)
from app.services import cv_review

router = APIRouter(prefix="/cv-review", tags=["cv-review"])


@router.get("", response_model=ReviewList)
def list_queue(
    response: Response,
    session: DB,
    actor: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    reason: ReviewReason | None = None,
):
    response.headers["Cache-Control"] = "no-store"
    return cv_review.list_files(session, actor, page=page, page_size=page_size, reason=reason)


@router.get("/{file_id}", response_model=ReviewDetail)
def review_detail(file_id: UUID, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return cv_review.detail(session, actor, file_id)


@router.post("/{file_id}/retry", response_model=ReviewAccepted, status_code=202)
def retry_file(
    file_id: UUID, body: ReviewRetry, response: Response, session: DB, actor: CurrentUser
):
    response.headers["Cache-Control"] = "no-store"
    return cv_review.retry(session, actor, file_id, body)


@router.post("/{file_id}/identity-check", response_model=IdentityCheck)
def check_identity(
    file_id: UUID, body: ReviewText, response: Response, session: DB, actor: CurrentUser
):
    response.headers["Cache-Control"] = "no-store"
    return cv_review.check_text(session, actor, file_id, body.text)
