"""Admin operations monitoring and metadata-only AI usage aggregation."""

import imaplib
import smtplib
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import cast
from uuid import UUID
from zoneinfo import ZoneInfo

from hr_ats_ai.llm import LLMUsageRecord
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import case, exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.permissions import authorize
from app.core.rate_limit import check_limit
from app.email import oauth2 as email_oauth2
from app.email import smtp as email_smtp
from app.models.candidates import Candidate, CvFile
from app.models.email import EmailMessage
from app.models.enums import EmailStatus, ProcessingStatus
from app.models.integrations import IntegrationEvent
from app.models.jobs import Job
from app.models.operations import LlmUsageEvent
from app.models.users import User
from app.schemas.operations import (
    AiJobUsageRow,
    AiModelUsageRow,
    AiTaskKind,
    AiUsageSummary,
    ConnectionCheckResponse,
    ConnectionCheckStatus,
    ConnectionTarget,
    CvPipelineSummary,
    EmailPipelineSummary,
    OperationsStatusResponse,
    QueueDepthSummary,
    WebhookPipelineSummary,
)
from app.services.audit import record_audit
from app.zalo import client as zalo_client


def record_llm_usage(
    session: Session,
    records: Sequence[LLMUsageRecord],
    *,
    task: AiTaskKind,
    job_id: UUID | None = None,
) -> None:
    """Persist metadata-only LLM call records inside the caller's transaction."""
    for item in records:
        session.add(
            LlmUsageEvent(
                task=task,
                provider=item.provider[:40],
                model=(item.model or "unknown")[:200],
                outcome=item.outcome[:40],
                input_tokens=item.input_tokens,
                output_tokens=item.output_tokens,
                duration_ms=max(0.0, float(item.duration_ms)),
                job_id=job_id,
            )
        )


_TRANSIENT_OUTCOMES = ("retry_http", "retry_network")
_UNBILLED_PROVIDERS = frozenset({"fake", "ollama"})


def _estimate_cost(
    input_tokens: int,
    output_tokens: int,
    settings: Settings,
    *,
    has_tokens: bool = True,
    provider: str | None = None,
) -> float | None:
    if (
        not has_tokens
        or settings.llm_input_cost_per_1m_usd is None
        or settings.llm_output_cost_per_1m_usd is None
        or (provider is not None and provider in _UNBILLED_PROVIDERS)
    ):
        return None
    cost = (input_tokens / 1_000_000.0) * settings.llm_input_cost_per_1m_usd + (
        output_tokens / 1_000_000.0
    ) * settings.llm_output_cost_per_1m_usd
    return round(cost, 6)


def _read_queues(redis_client: Redis) -> QueueDepthSummary:
    try:
        depths = {
            name: int(cast(int, redis_client.llen(name))) for name in ("ai", "email", "default")
        }
        return QueueDepthSummary(
            available=True,
            ai=depths["ai"],
            email=depths["email"],
            default=depths["default"],
        )
    except RedisError:
        return QueueDepthSummary(available=False, ai=None, email=None, default=None)


def get_operations_status(
    session: Session,
    redis_client: Redis,
    actor: User,
    settings: Settings,
    *,
    days: int = 30,
) -> OperationsStatusResponse:
    authorize(actor, "operations.view")

    now = datetime.now(UTC)
    today = now.astimezone(ZoneInfo(settings.tz)).date()
    since = now - timedelta(days=days)
    pricing_configured = (
        settings.llm_input_cost_per_1m_usd is not None
        and settings.llm_output_cost_per_1m_usd is not None
    )

    queues = _read_queues(redis_client)

    # CV pipeline current + window counts (excludes soft-deleted files)
    cv_pending = (
        session.scalar(
            select(func.count())
            .select_from(CvFile)
            .where(CvFile.deleted_at.is_(None), CvFile.status == ProcessingStatus.pending)
        )
        or 0
    )
    cv_running = (
        session.scalar(
            select(func.count())
            .select_from(CvFile)
            .where(CvFile.deleted_at.is_(None), CvFile.status == ProcessingStatus.running)
        )
        or 0
    )
    eligible = exists(
        select(Candidate.id).where(
            Candidate.id == CvFile.candidate_id,
            Candidate.deleted_at.is_(None),
            Candidate.merged_into_id.is_(None),
            Candidate.expired_at.is_(None),
            Candidate.purge_pending_at.is_(None),
            Candidate.retention_until >= today,
        )
    )
    target_eligible = exists(
        select(Candidate.id).where(
            Candidate.id == CvFile.review_candidate_id,
            Candidate.deleted_at.is_(None),
            Candidate.merged_into_id.is_(None),
            Candidate.expired_at.is_(None),
            Candidate.purge_pending_at.is_(None),
            Candidate.retention_until >= today,
        )
    )
    cv_needs_review = (
        session.scalar(
            select(func.count())
            .select_from(CvFile)
            .where(
                CvFile.deleted_at.is_(None),
                CvFile.status == ProcessingStatus.failed,
                CvFile.storage_key.is_not(None),
                or_(CvFile.candidate_id.is_(None), eligible),
                or_(CvFile.review_candidate_id.is_(None), target_eligible),
            )
        )
        or 0
    )
    cv_done_window = (
        session.scalar(
            select(func.count())
            .select_from(CvFile)
            .where(
                CvFile.deleted_at.is_(None),
                CvFile.status == ProcessingStatus.done,
                CvFile.updated_at >= since,
            )
        )
        or 0
    )
    cv_failed_window = (
        session.scalar(
            select(func.count())
            .select_from(CvFile)
            .where(
                CvFile.deleted_at.is_(None),
                CvFile.status == ProcessingStatus.failed,
                CvFile.updated_at >= since,
            )
        )
        or 0
    )
    cv_terminal = cv_done_window + cv_failed_window
    failure_rate = round(cv_failed_window / cv_terminal, 4) if cv_terminal > 0 else None

    # Email pipeline counts
    email_queued = (
        session.scalar(
            select(func.count())
            .select_from(EmailMessage)
            .where(EmailMessage.deleted_at.is_(None), EmailMessage.status == EmailStatus.queued)
        )
        or 0
    )
    email_sent_window = (
        session.scalar(
            select(func.count())
            .select_from(EmailMessage)
            .where(
                EmailMessage.deleted_at.is_(None),
                EmailMessage.status == EmailStatus.sent,
                EmailMessage.sent_at >= since,
            )
        )
        or 0
    )
    email_failed_window = (
        session.scalar(
            select(func.count())
            .select_from(EmailMessage)
            .where(
                EmailMessage.deleted_at.is_(None),
                EmailMessage.status == EmailStatus.failed,
                EmailMessage.updated_at >= since,
            )
        )
        or 0
    )

    # Integration webhooks counts
    webhook_pending = (
        session.scalar(
            select(func.count())
            .select_from(IntegrationEvent)
            .where(
                IntegrationEvent.delivered_at.is_(None),
                IntegrationEvent.failed_at.is_(None),
                (IntegrationEvent.expires_at.is_(None) | (IntegrationEvent.expires_at > now)),
            )
        )
        or 0
    )
    webhook_delivered_window = (
        session.scalar(
            select(func.count())
            .select_from(IntegrationEvent)
            .where(IntegrationEvent.delivered_at >= since)
        )
        or 0
    )
    webhook_failed_window = (
        session.scalar(
            select(func.count())
            .select_from(IntegrationEvent)
            .where(IntegrationEvent.failed_at >= since)
        )
        or 0
    )

    # Terminal AI usage totals (exclude transient transport retries so recovered calls
    # do not inflate failure counts or overlap attempt latency).
    terminal_filter = (
        LlmUsageEvent.created_at >= since,
        LlmUsageEvent.outcome.notin_(_TRANSIENT_OUTCOMES),
    )
    ok_expr = case((LlmUsageEvent.outcome == "ok", 1), else_=0)
    fail_expr = case((LlmUsageEvent.outcome != "ok", 1), else_=0)
    billed_filter = LlmUsageEvent.provider.notin_(tuple(_UNBILLED_PROVIDERS))
    billed_in_expr = func.sum(case((billed_filter, LlmUsageEvent.input_tokens), else_=None))
    billed_out_expr = func.sum(case((billed_filter, LlmUsageEvent.output_tokens), else_=None))

    total_row = session.execute(
        select(
            func.count(LlmUsageEvent.id),
            func.coalesce(func.sum(ok_expr), 0),
            func.coalesce(func.sum(fail_expr), 0),
            func.coalesce(func.sum(LlmUsageEvent.input_tokens), 0),
            func.coalesce(func.sum(LlmUsageEvent.output_tokens), 0),
            func.avg(LlmUsageEvent.duration_ms),
            billed_in_expr,
            billed_out_expr,
        ).where(*terminal_filter)
    ).one()
    total_calls = int(total_row[0] or 0)
    ok_calls = int(total_row[1] or 0)
    failed_calls = int(total_row[2] or 0)
    total_in = int(total_row[3] or 0)
    total_out = int(total_row[4] or 0)
    avg_ms = round(float(total_row[5]), 1) if total_row[5] is not None else None
    total_has_billed_tokens = total_row[6] is not None or total_row[7] is not None
    total_cost = _estimate_cost(
        int(total_row[6] or 0),
        int(total_row[7] or 0),
        settings,
        has_tokens=total_has_billed_tokens,
    )

    model_rows = session.execute(
        select(
            LlmUsageEvent.task,
            LlmUsageEvent.provider,
            LlmUsageEvent.model,
            func.count(LlmUsageEvent.id),
            func.coalesce(func.sum(fail_expr), 0),
            func.sum(LlmUsageEvent.input_tokens),
            func.sum(LlmUsageEvent.output_tokens),
            func.avg(LlmUsageEvent.duration_ms),
        )
        .where(*terminal_filter)
        .group_by(LlmUsageEvent.task, LlmUsageEvent.provider, LlmUsageEvent.model)
        .order_by(func.count(LlmUsageEvent.id).desc(), LlmUsageEvent.task, LlmUsageEvent.model)
    ).all()

    ai_by_model = [
        AiModelUsageRow(
            task=cast(AiTaskKind, row[0]),
            provider=row[1],
            model=row[2],
            calls=int(row[3] or 0),
            failed_calls=int(row[4] or 0),
            input_tokens=int(row[5] or 0),
            output_tokens=int(row[6] or 0),
            avg_duration_ms=round(float(row[7]), 1) if row[7] is not None else None,
            estimated_cost_usd=_estimate_cost(
                int(row[5] or 0),
                int(row[6] or 0),
                settings,
                has_tokens=row[5] is not None or row[6] is not None,
                provider=row[1],
            ),
        )
        for row in model_rows
    ]

    token_sum = func.coalesce(func.sum(LlmUsageEvent.input_tokens), 0) + func.coalesce(
        func.sum(LlmUsageEvent.output_tokens), 0
    )
    job_rows = session.execute(
        select(
            Job.id,
            Job.title,
            func.count(LlmUsageEvent.id),
            func.coalesce(func.sum(LlmUsageEvent.input_tokens), 0),
            func.coalesce(func.sum(LlmUsageEvent.output_tokens), 0),
            billed_in_expr,
            billed_out_expr,
        )
        .join(Job, Job.id == LlmUsageEvent.job_id)
        .where(*terminal_filter, LlmUsageEvent.job_id.is_not(None))
        .group_by(Job.id, Job.title)
        .order_by(token_sum.desc(), func.count(LlmUsageEvent.id).desc(), Job.id)
        .limit(10)
    ).all()

    ai_by_job = [
        AiJobUsageRow(
            job_id=row[0],
            job_title=row[1],
            calls=int(row[2] or 0),
            input_tokens=int(row[3] or 0),
            output_tokens=int(row[4] or 0),
            estimated_cost_usd=_estimate_cost(
                int(row[5] or 0),
                int(row[6] or 0),
                settings,
                has_tokens=row[5] is not None or row[6] is not None,
            ),
        )
        for row in job_rows
    ]

    return OperationsStatusResponse(
        window_days=days,
        generated_at=now,
        pricing_configured=pricing_configured,
        queues=queues,
        cv_pipeline=CvPipelineSummary(
            pending=cv_pending,
            running=cv_running,
            needs_review=cv_needs_review,
            done_in_window=cv_done_window,
            failed_in_window=cv_failed_window,
            failure_rate=failure_rate,
        ),
        email_pipeline=EmailPipelineSummary(
            queued=email_queued,
            sent_in_window=email_sent_window,
            failed_in_window=email_failed_window,
        ),
        webhooks=WebhookPipelineSummary(
            pending=webhook_pending,
            delivered_in_window=webhook_delivered_window,
            failed_in_window=webhook_failed_window,
        ),
        ai_summary=AiUsageSummary(
            total_calls=total_calls,
            ok_calls=ok_calls,
            failed_calls=failed_calls,
            total_input_tokens=total_in,
            total_output_tokens=total_out,
            avg_duration_ms=avg_ms,
            estimated_cost_usd=total_cost,
        ),
        ai_by_model=ai_by_model,
        ai_by_job=ai_by_job,
    )


CONNECTION_TEST_RATE_LIMIT_PER_MINUTE = 10


def _probe_smtp(settings: Settings) -> tuple[ConnectionCheckStatus, str, str]:
    auth_mode = settings.smtp_auth_mode
    if not settings.smtp_host.strip():
        return "error", "SMTP_NOT_CONFIGURED", auth_mode
    if auth_mode != "password" and not email_oauth2.oauth_configured(
        settings, settings.smtp_user, channel="smtp"
    ):
        return "error", "SMTP_NOT_CONFIGURED", auth_mode
    try:
        email_smtp.verify_connection(settings)
    except smtplib.SMTPAuthenticationError as exc:
        if exc.smtp_code == 530:
            return "error", "SMTP_TLS_REQUIRED", auth_mode
        return "error", "SMTP_AUTH_FAILED", auth_mode
    except (smtplib.SMTPException, OSError):
        return "error", "SMTP_CONNECTION_FAILED", auth_mode
    return "ok", "SMTP_OK", auth_mode


def _probe_imap(settings: Settings) -> tuple[ConnectionCheckStatus, str, str]:
    if not settings.imap_enabled:
        return "disabled", "IMAP_DISABLED", "disabled"
    from app.email import inbound as email_inbound

    auth_mode = settings.imap_auth_mode
    if not email_inbound._imap_credentials_ready(settings):
        return "error", "IMAP_NOT_CONFIGURED", auth_mode
    try:
        email_inbound.verify_connection(settings)
    except LookupError:
        return "error", "IMAP_FOLDER_UNAVAILABLE", auth_mode
    except imaplib.IMAP4.abort:
        return "error", "IMAP_CONNECTION_FAILED", auth_mode
    except (ValueError, imaplib.IMAP4.error):
        return "error", "IMAP_AUTH_FAILED", auth_mode
    except OSError:
        return "error", "IMAP_CONNECTION_FAILED", auth_mode
    return "ok", "IMAP_OK", auth_mode


def _probe_zalo(settings: Settings, redis_client: Redis) -> tuple[ConnectionCheckStatus, str, str]:
    if not settings.zalo_zns_enabled:
        return "disabled", "ZALO_DISABLED", "disabled"
    from app.workers.tasks import worker_session

    try:
        zalo_client.get_oa_access_token(
            settings,
            force_refresh=False,
            redis_client=redis_client,
            secret_store=zalo_client.DbSecretStore(worker_session),
        )
    except zalo_client.ZaloClientError as exc:
        code = "ZALO_NOT_CONFIGURED" if exc.code == "ZALO_NOT_CONFIGURED" else "ZALO_OAUTH_FAILED"
        return "error", code, "zalo_oa_v4"
    except Exception:
        return "error", "ZALO_CONNECTION_FAILED", "zalo_oa_v4"
    return "ok", "ZALO_OK", "zalo_oa_v4"


def test_service_connection(
    session: Session,
    redis_client: Redis,
    actor: User,
    settings: Settings,
    target: ConnectionTarget,
    *,
    ip: str | None = None,
) -> ConnectionCheckResponse:
    """Admin-only server-side connectivity check; never sends messages or accepts user hosts."""
    authorize(actor, "operations.view")
    check_limit(
        redis_client,
        settings,
        "ops_conn_test",
        str(actor.id),
        CONNECTION_TEST_RATE_LIMIT_PER_MINUTE,
    )
    started = monotonic()
    if target == "smtp":
        status, code, auth_mode = _probe_smtp(settings)
    elif target == "imap":
        status, code, auth_mode = _probe_imap(settings)
    else:
        status, code, auth_mode = _probe_zalo(settings, redis_client)
    duration_ms = max(0, int(round((monotonic() - started) * 1000)))
    checked_at = datetime.now(UTC)
    record_audit(
        session,
        actor_id=actor.id,
        action="operations.connection_test",
        entity="settings",
        entity_id=actor.id,
        ip=ip,
        details={"target": target, "status": status, "code": code},
    )
    session.commit()
    return ConnectionCheckResponse(
        target=target,
        status=status,
        code=code,
        auth_mode=auth_mode,
        duration_ms=duration_ms,
        checked_at=checked_at,
    )
