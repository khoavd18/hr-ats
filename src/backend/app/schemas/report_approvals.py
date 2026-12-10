from datetime import date, datetime
from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, Field, StrictBool, StrictInt, field_validator, model_validator

from app.schemas.reports import ReportInput

ReportKind = Literal["daily", "weekly"]
Count = Annotated[StrictInt, Field(ge=0)]


class ReportSnapshot(BaseModel):
    model_config = {"extra": "forbid"}
    new_cvs: Count
    screened: Count
    submitted: Count
    interviews: Count
    offers: Count
    placements: Count
    overdue_jobs: Count


class CreateReport(BaseModel):
    model_config = {"extra": "forbid"}
    kind: ReportKind
    report_date: date | None = None

    @field_validator("report_date", mode="before")
    @classmethod
    def calendar_date(cls, value):
        return ReportInput.calendar_date(value)


class ReportRevision(BaseModel):
    model_config = {"extra": "forbid"}
    expected_revision: Annotated[StrictInt, Field(ge=1, le=2147483647)]


class EditReport(ReportRevision):
    text: str = Field(min_length=1, max_length=2000)


class ApproveReport(ReportRevision):
    email_recipient_ids: list[UUID] = Field(default_factory=list, max_length=50)
    send_telegram: StrictBool = False

    @model_validator(mode="after")
    def targets_required(self) -> Self:
        if not self.email_recipient_ids and not self.send_telegram:
            raise ValueError("At least one delivery target is required")
        if len(set(self.email_recipient_ids)) != len(self.email_recipient_ids):
            raise ValueError("Duplicate recipients")
        return self


class RetryReportDelivery(BaseModel):
    model_config = {"extra": "forbid"}
    delivery_id: UUID


class DeliveryDetail(BaseModel):
    id: UUID
    channel: Literal["email", "telegram"]
    recipient_id: UUID | None
    recipient_name: str | None
    status: Literal["queued", "sending", "sent", "failed", "uncertain"]
    sent_at: datetime | None
    error_code: str | None


class ReportDetail(BaseModel):
    id: UUID
    kind: ReportKind
    from_date: date
    to_date: date
    as_of: datetime
    snapshot: ReportSnapshot
    definition_status: Literal["draft"]
    status: Literal["pending", "generating", "ready", "failed", "approved"]
    revision: int
    text: str | None
    ai_text: str | None
    ai_model: str | None
    ai_prompt_version: str | None
    approved_by: UUID | None
    approved_at: datetime | None
    approved_revision: int | None
    deliveries: list[DeliveryDetail]
    created_at: datetime
    updated_at: datetime


class ReportList(BaseModel):
    items: list[ReportDetail]
    total: int


class EmailRecipient(BaseModel):
    id: UUID
    full_name: str
    email: str


class ReportOptions(BaseModel):
    email_recipients: list[EmailRecipient]
    telegram_enabled: bool
