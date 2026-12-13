"""Human stage changes and the minimal cards needed by the Job pipeline."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated, Self
from uuid import UUID

from pydantic import BaseModel, Field, StringConstraints, model_validator

from app.models.enums import AiLevel, ApplicationStage, ProcessingStatus
from app.schemas.core import ApplicationRead
from app.schemas.email import SuggestedEmail
from app.schemas.users import InputModel


class RejectedReason(StrEnum):
    missing_skills = "thiếu kỹ năng"
    missing_experience = "thiếu kinh nghiệm"
    salary_mismatch = "lương không phù hợp"
    no_response = "ứng viên không phản hồi"
    hiring_unit_declined = "đơn vị tuyển từ chối"
    other = "khác"


class MoveInput(InputModel):
    to_stage: ApplicationStage
    note: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]
        | None
    ) = None
    rejected_reason: RejectedReason | None = None

    @model_validator(mode="after")
    def rejection(self) -> Self:
        if (self.to_stage == ApplicationStage.rejected) != (self.rejected_reason is not None):
            raise ValueError("Rejection reason required only for rejected stage")
        return self


class MoveResponse(BaseModel):
    application: ApplicationRead
    suggested_email: SuggestedEmail | None = None
    email_notice: str | None = None


class StageLabel(BaseModel):
    code: ApplicationStage
    label: str


class PipelineCard(BaseModel):
    id: UUID
    candidate_id: UUID
    candidate_name: str
    stage: ApplicationStage
    stage_entered_at: datetime
    owner_id: UUID
    ai_status: ProcessingStatus
    ai_level: AiLevel | None


class PipelineColumn(BaseModel):
    stage: ApplicationStage
    items: list[PipelineCard]
    total: int


class JobPipeline(BaseModel):
    columns: list[PipelineColumn]
    total: int


class BulkMoveInput(InputModel):
    application_ids: Annotated[list[UUID], Field(min_length=1, max_length=50)]
    to_stage: ApplicationStage
    note: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10000)]
        | None
    ) = None
    rejected_reason: RejectedReason | None = None

    @model_validator(mode="after")
    def rejection(self) -> Self:
        if (self.to_stage == ApplicationStage.rejected) != (self.rejected_reason is not None):
            raise ValueError("Rejection reason required only for rejected stage")
        return self


class BulkUndoInput(InputModel):
    application_ids: Annotated[list[UUID], Field(min_length=1, max_length=50)]


class BulkStageItem(BaseModel):
    application_id: UUID
    from_stage: ApplicationStage
    to_stage: ApplicationStage


class BulkStageFailure(BaseModel):
    application_id: UUID
    code: str


class BulkStageResponse(BaseModel):
    succeeded: list[BulkStageItem]
    failed: list[BulkStageFailure]
