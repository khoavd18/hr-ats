from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field

from app.models.enums import ProcessingStatus
from app.schemas.users import InputModel

ReviewReason = Literal["identity", "privacy", "unreadable", "processing"]


class ReviewItem(InputModel):
    id: UUID
    original_filename: str | None
    mime_type: str
    size_bytes: int
    created_at: datetime
    job_id: UUID | None
    job_title: str | None
    source: str
    reason: ReviewReason
    status: ProcessingStatus
    review_revision: int


class ReviewList(InputModel):
    items: list[ReviewItem]
    total: int
    page: int
    page_size: int


class IdentityMatch(InputModel):
    id: UUID
    full_name: str | None
    email: str | None
    phone: str | None


class IdentityCheck(InputModel):
    identity_match: IdentityMatch | None
    identity_blocked: bool


class ReviewDetail(ReviewItem, IdentityCheck):
    extracted_text: str | None
    review_text: str | None


class ReviewText(InputModel):
    text: Annotated[str, Field(min_length=1, max_length=200000)] | None = None


class ReviewRetry(InputModel):
    expected_revision: Annotated[int, Field(strict=True, ge=0)]
    text: Annotated[str, Field(min_length=1, max_length=200000)] | None = None
    candidate_id: UUID | None = None
    confirm_identity: bool = False


class ReviewAccepted(InputModel):
    id: UUID
    status: ProcessingStatus
    review_revision: int
