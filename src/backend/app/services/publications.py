"""Manual opt-in Job publishing service (T43 / W7)."""

import logging
from datetime import UTC, datetime
from typing import cast
from uuid import UUID, uuid4

from kombu.exceptions import OperationalError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.permissions import authorize
from app.models import IntegrationEvent, Job, JobPublication, User, WebhookEndpoint
from app.models.enums import JobStatus
from app.schemas.publications import (
    PUBLISH_CHANNEL_ORDER,
    PublicationAction,
    PublicationList,
    PublicationRead,
    PublicationReceipt,
    PublicationSnapshot,
    PublicationStatus,
    PublishChannel,
)
from app.services.audit import record_audit
from app.services.integration_events import PATHS, queue_notification
from app.workers.integration_webhooks import deliver_integration_webhooks

logger = logging.getLogger(__name__)


def publishing_enabled(session: Session) -> bool:
    return (
        get_settings().integration_webhooks_enabled
        and session.scalar(
            select(WebhookEndpoint.enabled).where(WebhookEndpoint.path == PATHS["job-publishing"])
        )
        is True
    )


def _serialize(channel: PublishChannel, row: JobPublication | None) -> PublicationRead:
    if row is None:
        return PublicationRead(
            channel=channel,
            status="not_published",
            action="publish",
            revision=0,
            synced_revision=0,
            external_id=None,
            external_url=None,
            last_error_code=None,
            requested_at=None,
            synced_at=None,
        )
    return PublicationRead(
        channel=cast(PublishChannel, row.channel),
        status=cast(PublicationStatus, row.status),
        action=cast(PublicationAction, row.action),
        revision=row.revision,
        synced_revision=row.synced_revision,
        external_id=row.external_id,
        external_url=row.external_url,
        last_error_code=row.last_error_code,
        requested_at=row.requested_at,
        synced_at=row.synced_at,
    )


def _wake_worker() -> None:
    try:
        deliver_integration_webhooks.delay()
    except OperationalError:
        logger.warning("Unable to wake the integration delivery worker")


def list_publications(session: Session, actor: User, job_id: UUID) -> PublicationList:
    authorize(actor, "jobs.publish")
    if session.get(Job, job_id) is None:
        raise AppError("NOT_FOUND", "Không tìm thấy vị trí tuyển dụng.", 404)
    rows = {
        row.channel: row
        for row in session.scalars(select(JobPublication).where(JobPublication.job_id == job_id))
    }
    return PublicationList(
        enabled=publishing_enabled(session),
        items=[_serialize(channel, rows.get(channel)) for channel in PUBLISH_CHANNEL_ORDER],
    )


def request_publish(
    session: Session,
    actor: User,
    job_id: UUID,
    channel: PublishChannel,
    *,
    ip: str | None = None,
) -> PublicationRead:
    authorize(actor, "jobs.publish")
    job = session.get(Job, job_id, with_for_update=True)
    if job is None:
        raise AppError("NOT_FOUND", "Không tìm thấy vị trí tuyển dụng.", 404)
    if not publishing_enabled(session):
        raise AppError("INTEGRATION_DISABLED", "Chưa bật tích hợp đăng tin tuyển dụng.", 409)
    if job.status != JobStatus.open:
        raise AppError("JOB_NOT_OPEN", "Chỉ có thể đăng tin cho vị trí đang mở tuyển.", 409)
    now = datetime.now(UTC)
    row = session.scalar(
        select(JobPublication)
        .where(JobPublication.job_id == job.id, JobPublication.channel == channel)
        .with_for_update()
    )
    if row is None:
        row = JobPublication(
            id=uuid4(),
            job_id=job.id,
            channel=channel,
            revision=0,
            synced_revision=0,
        )
        session.add(row)
    row.revision += 1
    row.action = "publish"
    row.status = "pending"
    row.requested_by = actor.id
    row.requested_at = now
    row.last_error_code = None
    row.updated_at = now
    session.flush()
    event_id = queue_notification(
        session,
        "job.publication_changed",
        uuid4(),
        {"job_id": str(job.id), "channel": channel, "revision": row.revision},
        now,
    )
    if event_id is None:
        session.rollback()
        raise AppError("INTEGRATION_DISABLED", "Chưa bật tích hợp đăng tin tuyển dụng.", 409)
    record_audit(
        session,
        actor_id=actor.id,
        action="job.publish_requested",
        entity="job",
        entity_id=job.id,
        ip=ip,
        details={"channel": channel, "revision": row.revision},
    )
    result = _serialize(channel, row)
    session.commit()
    _wake_worker()
    return result


def request_unpublish(
    session: Session,
    actor: User,
    job_id: UUID,
    channel: PublishChannel,
    *,
    ip: str | None = None,
) -> PublicationRead:
    authorize(actor, "jobs.publish")
    job = session.get(Job, job_id, with_for_update=True)
    if job is None:
        raise AppError("NOT_FOUND", "Không tìm thấy vị trí tuyển dụng.", 404)
    if not publishing_enabled(session):
        raise AppError("INTEGRATION_DISABLED", "Chưa bật tích hợp đăng tin tuyển dụng.", 409)
    row = session.scalar(
        select(JobPublication)
        .where(JobPublication.job_id == job.id, JobPublication.channel == channel)
        .with_for_update()
    )
    if row is None or row.revision == 0:
        raise AppError(
            "NOT_PUBLISHED",
            "Vị trí này chưa có yêu cầu đăng tin trên kênh đã chọn.",
            409,
        )
    now = datetime.now(UTC)
    row.revision += 1
    row.action = "unpublish"
    row.status = "pending"
    row.requested_by = actor.id
    row.requested_at = now
    row.last_error_code = None
    row.updated_at = now
    session.flush()
    event_id = queue_notification(
        session,
        "job.publication_changed",
        uuid4(),
        {"job_id": str(job.id), "channel": channel, "revision": row.revision},
        now,
    )
    if event_id is None:
        session.rollback()
        raise AppError("INTEGRATION_DISABLED", "Chưa bật tích hợp đăng tin tuyển dụng.", 409)
    record_audit(
        session,
        actor_id=actor.id,
        action="job.unpublish_requested",
        entity="job",
        entity_id=job.id,
        ip=ip,
        details={"channel": channel, "revision": row.revision},
    )
    result = _serialize(channel, row)
    session.commit()
    _wake_worker()
    return result


def snapshot(
    session: Session, sponsor: User, job_id: UUID, channel: PublishChannel
) -> PublicationSnapshot:
    authorize(sponsor, "jobs.publish")
    if not publishing_enabled(session):
        raise AppError("INTEGRATION_DISABLED", "Chưa bật tích hợp đăng tin tuyển dụng.", 409)
    job = session.get(Job, job_id)
    row = session.scalar(
        select(JobPublication).where(
            JobPublication.job_id == job_id, JobPublication.channel == channel
        )
    )
    if job is None or row is None or row.revision < 1:
        raise AppError("NOT_FOUND", "Không tìm thấy yêu cầu đăng tin tuyển dụng.", 404)
    if row.action == "publish" and job.status != JobStatus.open:
        raise AppError("JOB_NOT_OPEN", "Chỉ có thể đăng tin cho vị trí đang mở tuyển.", 409)
    return PublicationSnapshot(
        job_id=job.id,
        channel=channel,
        revision=row.revision,
        action=cast(PublicationAction, row.action),
        title=job.title,
        description=job.description,
        must_have=list(job.must_have or []),
        nice_to_have=list(job.nice_to_have or []),
        location=job.location,
        employment_type=job.employment_type,
        headcount=job.headcount,
        deadline=job.deadline,
        external_id=row.external_id,
    )


def receive_receipt(
    session: Session,
    sponsor: User,
    job_id: UUID,
    channel: PublishChannel,
    body: PublicationReceipt,
) -> bool:
    authorize(sponsor, "jobs.publish")
    row = session.scalar(
        select(JobPublication)
        .where(JobPublication.job_id == job_id, JobPublication.channel == channel)
        .with_for_update()
    )
    if row is None or row.revision < 1:
        raise AppError("NOT_FOUND", "Không tìm thấy yêu cầu đăng tin tuyển dụng.", 404)
    event = session.get(IntegrationEvent, body.delivery_id)
    endpoint = session.get(WebhookEndpoint, event.endpoint_id) if event else None
    requested_revision = event.payload.get("revision") if event else None
    if (
        not publishing_enabled(session)
        or event is None
        or endpoint is None
        or endpoint.path != PATHS["job-publishing"]
        or event.event_type != "job.publication_changed"
        or event.payload.get("job_id") != str(job_id)
        or event.payload.get("channel") != channel
        or not isinstance(requested_revision, int)
        or body.revision < requested_revision
    ):
        raise AppError("INVALID_PUBLICATION_RECEIPT", "Xác nhận đăng tin không hợp lệ.", 409)
    if body.revision != row.revision:
        return False
    expected_success = "published" if row.action == "publish" else "unpublished"
    if body.status not in {expected_success, "failed"}:
        raise AppError("INVALID_PUBLICATION_RECEIPT", "Xác nhận đăng tin không hợp lệ.", 409)
    if body.status != "published" and body.external_url is not None:
        raise AppError("INVALID_PUBLICATION_RECEIPT", "Xác nhận đăng tin không hợp lệ.", 409)
    if body.status != "failed" and body.error_code is not None:
        raise AppError("INVALID_PUBLICATION_RECEIPT", "Xác nhận đăng tin không hợp lệ.", 409)
    if row.synced_revision == body.revision:
        if row.status != body.status:
            raise AppError("INVALID_PUBLICATION_RECEIPT", "Xác nhận đăng tin không hợp lệ.", 409)
        return True
    now = datetime.now(UTC)
    row.synced_revision = body.revision
    row.status = body.status
    if body.external_id is not None:
        row.external_id = body.external_id
    if body.status == "published":
        row.external_url = body.external_url
        row.last_error_code = None
    elif body.status == "unpublished":
        row.external_url = None
        row.last_error_code = None
    else:
        if row.action == "publish":
            row.external_url = None
            row.last_error_code = body.error_code or "PUBLISH_FAILED"
        else:
            row.last_error_code = body.error_code or "UNPUBLISH_FAILED"
    row.synced_at = now
    row.updated_at = now
    record_audit(
        session,
        actor_id=sponsor.id,
        action="job.publication_synced",
        entity="job",
        entity_id=job_id,
        details={"channel": channel, "revision": body.revision, "status": body.status},
    )
    session.commit()
    return True
