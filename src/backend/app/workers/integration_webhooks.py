import json
import logging
from datetime import UTC, datetime, timedelta
from time import monotonic
from typing import Literal

import httpx
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.models import IntegrationEvent, WebhookEndpoint
from app.services.integration_events import PATHS, WEBHOOK_PATH, validate_payload, webhook_signature
from app.workers.celery_app import celery_app
from app.workers.tasks import worker_session

logger = logging.getLogger(__name__)
RETRY_DELAYS = (60, 300, 900)
MAX_ACK_BYTES = 1024
HTTP_TIMEOUT = 5.0


def send_event(
    settings: Settings, path: str, event: IntegrationEvent, now: datetime
) -> bool | Literal["retry"]:
    # Old scheduled broadcasts have no human approval. Do not deliver a queued
    # pre-upgrade event after enabling the reviewed-report workflow.
    if event.event_type == "report.daily_ready":
        return False
    if not WEBHOOK_PATH.fullmatch(path):
        return False
    event_id = str(event.id)
    timestamp = str(int(now.timestamp()))
    try:
        validate_payload(event.event_type, event.payload)
        body = json.dumps(
            {
                "event_id": event_id,
                "event_type": event.event_type,
                "version": 1,
                "data": event.payload,
            },
            separators=(",", ":"),
            sort_keys=True,
        ).encode()
        timeout = (
            30.0
            if path in {PATHS["calendar"], PATHS["daily-report"], PATHS["job-publishing"]}
            else HTTP_TIMEOUT
        )
        deadline = monotonic() + timeout
        with httpx.stream(
            "POST",
            settings.integration_webhook_origin + path,
            content=body,
            headers={
                "Content-Type": "application/json",
                "Accept-Encoding": "identity",
                "X-HR-ATS-Timestamp": timestamp,
                "X-HR-ATS-Signature": webhook_signature(
                    settings.integration_webhook_secret.get_secret_value(), timestamp, path, body
                ),
            },
            timeout=timeout,
            follow_redirects=False,
            trust_env=False,
        ) as response:
            if response.status_code == 429 or response.is_server_error:
                return "retry"
            if not response.is_success:
                return False
            ack = bytearray()
            for chunk in response.iter_raw():
                if len(ack) + len(chunk) > MAX_ACK_BYTES or monotonic() > deadline:
                    return False
                ack.extend(chunk)
        reply = json.loads(ack)
    except httpx.TransportError:
        return "retry"
    except (httpx.InvalidURL, ValueError, RecursionError):
        return False
    return (
        isinstance(reply, dict)
        and reply.get("received") is True
        and reply.get("event_id") == event_id
    )


def deliver_next(session: Session, settings: Settings, now: datetime) -> bool:
    delivery = session.execute(
        select(IntegrationEvent, WebhookEndpoint.path)
        .join(WebhookEndpoint)
        .where(
            WebhookEndpoint.enabled.is_(True),
            IntegrationEvent.delivered_at.is_(None),
            IntegrationEvent.failed_at.is_(None),
            IntegrationEvent.next_attempt_at <= now,
            or_(IntegrationEvent.expires_at.is_(None), IntegrationEvent.expires_at > now),
        )
        .order_by(IntegrationEvent.next_attempt_at, IntegrationEvent.id)
        .limit(1)
        .with_for_update(of=IntegrationEvent, skip_locked=True)
    ).one_or_none()
    if delivery is None:
        return False
    event, path = delivery
    event.attempts = min(event.attempts + 1, len(RETRY_DELAYS) + 1)
    outcome = send_event(settings, path, event, now)
    if event.event_type == "report.approved":
        from app.models.report_approvals import ReportDelivery

        report_delivery = session.scalar(
            select(ReportDelivery)
            .where(
                ReportDelivery.integration_event_id == event.id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        if report_delivery is not None and report_delivery.status == "sent":
            # An authenticated receipt may commit even when the HTTP ACK is lost.
            outcome = True
        elif outcome is not True and report_delivery is not None:
            if report_delivery.status in {"sending", "uncertain", "failed"}:
                if report_delivery.status == "sending":
                    report_delivery.status = "uncertain"
                    report_delivery.last_error_code = "REPORT_TELEGRAM_UNCERTAIN"
                event.failed_at = now
                session.commit()
                return True
            if event.attempts >= len(RETRY_DELAYS) + 1:
                report_delivery.status = "failed"
                report_delivery.last_error_code = "REPORT_WEBHOOK_FAILED"
                event.failed_at = now
                session.commit()
                return True
    if outcome is True:
        event.delivered_at = now
    else:
        if outcome == "retry" or event.attempts <= len(RETRY_DELAYS):
            delay = RETRY_DELAYS[min(event.attempts, len(RETRY_DELAYS)) - 1]
            event.next_attempt_at = now + timedelta(seconds=delay)
        else:
            event.failed_at = now
        logger.warning("Integration webhook delivery failed for event %s", event.id)
    session.commit()
    return True


@celery_app.task(name="deliver_integration_webhooks")
def deliver_integration_webhooks() -> None:
    settings = get_settings()
    if settings.integration_webhooks_enabled:
        with worker_session() as session:
            for _ in range(10):
                if not deliver_next(session, settings, datetime.now(UTC)):
                    break
