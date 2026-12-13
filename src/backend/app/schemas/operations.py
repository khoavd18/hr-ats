from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

AiTaskKind = Literal["parse_cv", "score_cv", "report_narrative"]
ConnectionTarget = Literal["smtp", "imap", "zalo"]
ConnectionCheckStatus = Literal["ok", "disabled", "error"]


class QueueDepthSummary(BaseModel):
    available: bool
    ai: int | None
    email: int | None
    default: int | None


class CvPipelineSummary(BaseModel):
    pending: int
    running: int
    needs_review: int
    done_in_window: int
    failed_in_window: int
    failure_rate: float | None


class EmailPipelineSummary(BaseModel):
    queued: int
    sent_in_window: int
    failed_in_window: int


class WebhookPipelineSummary(BaseModel):
    pending: int
    delivered_in_window: int
    failed_in_window: int


class AiUsageSummary(BaseModel):
    total_calls: int
    ok_calls: int
    failed_calls: int
    total_input_tokens: int
    total_output_tokens: int
    avg_duration_ms: float | None
    estimated_cost_usd: float | None


class AiModelUsageRow(BaseModel):
    task: AiTaskKind
    provider: str
    model: str
    calls: int
    failed_calls: int
    input_tokens: int
    output_tokens: int
    avg_duration_ms: float | None
    estimated_cost_usd: float | None


class AiJobUsageRow(BaseModel):
    job_id: UUID
    job_title: str
    calls: int
    input_tokens: int
    output_tokens: int
    estimated_cost_usd: float | None


class OperationsStatusResponse(BaseModel):
    window_days: int
    generated_at: datetime
    pricing_configured: bool
    queues: QueueDepthSummary
    cv_pipeline: CvPipelineSummary
    email_pipeline: EmailPipelineSummary
    webhooks: WebhookPipelineSummary
    ai_summary: AiUsageSummary
    ai_by_model: list[AiModelUsageRow]
    ai_by_job: list[AiJobUsageRow]


class ConnectionCheckResponse(BaseModel):
    target: ConnectionTarget
    status: ConnectionCheckStatus
    code: str
    auth_mode: str
    duration_ms: int
    checked_at: datetime
