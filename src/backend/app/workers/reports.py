"""Fixed schedules create aggregate drafts; only human approval enables delivery."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select

from app.core.config import get_settings
from app.models.report_approvals import ReportDelivery, ReportDraft
from app.reports.scheduled import ReportKind, queue_reports
from app.workers.celery_app import celery_app
from app.workers.tasks import worker_session

RECOVERY_BATCH_SIZE = 10


@celery_app.task(name="recover_report_deliveries")
def recover_report_deliveries() -> int:
    """Republish a bounded batch committed before a producer crash, never approve."""
    from app.services.report_delivery import dispatch_deliveries

    with worker_session() as session:
        queued_email_reports = select(ReportDelivery.report_id).where(
            ReportDelivery.channel == "email", ReportDelivery.status == "queued"
        )
        identifiers = list(
            session.scalars(
                select(ReportDraft.id)
                .where(
                    ReportDraft.status == "approved",
                    ReportDraft.approved_revision == ReportDraft.revision,
                    ReportDraft.approved_at.is_not(None),
                    ReportDraft.approved_by.is_not(None),
                    ReportDraft.id.in_(queued_email_reports),
                )
                .order_by(ReportDraft.created_at, ReportDraft.id)
                .limit(RECOVERY_BATCH_SIZE)
            )
        )
        for identifier in identifiers:
            dispatch_deliveries(session, identifier)
    return len(identifiers)


def generate_report(kind: ReportKind) -> int:
    with worker_session() as session:
        drafts = queue_reports(session, kind, datetime.now(UTC), get_settings())
    published = 0
    for draft_id in drafts:
        try:
            generate_report_draft.apply_async(args=[str(draft_id)])
            published += 1
        except Exception:
            # A repeated schedule recovers the committed pending draft.
            continue
    return published


@celery_app.task(name="generate_report_draft", acks_late=True)
def generate_report_draft(report_id: str) -> None:
    from app.services.report_approvals import generate_draft

    try:
        identifier = UUID(report_id)
    except (ValueError, TypeError, AttributeError):
        return
    generate_draft(identifier)


@celery_app.task(name="generate_daily_report")
def generate_daily_report() -> None:
    generate_report("daily")


@celery_app.task(name="generate_weekly_report")
def generate_weekly_report() -> None:
    generate_report("weekly")
