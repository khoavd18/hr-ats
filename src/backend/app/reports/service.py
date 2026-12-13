from dataclasses import replace
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.permissions import authorize
from app.models import User
from app.models.users import UserRole
from app.reports import queries
from app.schemas.reports import (
    AgreementMetric,
    AgreementReport,
    FunnelReport,
    HiringUnitsReport,
    Metrics,
    RecruiterMetrics,
    RecruitersReport,
    RejectionsReport,
    ReportInput,
    ReportPeriod,
    SourcesReport,
    SourcesReportInput,
    SummaryReport,
)


def summary(
    session: Session, actor: User, params: ReportInput, *, now: datetime | None = None
) -> SummaryReport:
    start, end, filters, period = queries.prepare(session, actor, params, now=now)
    return SummaryReport(
        period=period,
        metrics=queries.collect(session, start, end, filters)[None],
        new_cvs_by_day=queries.new_cvs_by_day(session, start, end, filters),
    )


def funnel(session: Session, actor: User, params: ReportInput) -> FunnelReport:
    start, end, filters, period = queries.prepare(session, actor, params)
    return FunnelReport(
        period=period, stages=queries.stage_conversion(session, start, end, filters)[None]
    )


def agreement(session: Session, actor: User, params: ReportInput) -> AgreementReport:
    start, end, filters, period = queries.prepare(session, actor, params)
    return AgreementReport(
        period=period,
        agreement=queries.ai_agreement(session, start, end, filters).get(None, AgreementMetric()),
    )


def recruiter_rows(
    session: Session,
    start: datetime,
    end: datetime,
    filters: queries.Filters,
    period: ReportPeriod,
) -> RecruitersReport:
    values = queries.collect(session, start, end, replace(filters, grouped=True))
    users = select(User.id, User.full_name)
    if filters.owner is not None:
        users = users.where(User.id == filters.owner)
    else:
        # Include inactive people and non-recruiter roles with attributed data;
        # zero rows for recruiters keep a quiet period visible to the team lead.
        users = users.where(
            (User.role == UserRole.recruiter) | User.id.in_([key for key in values if key])
        )
    items = [
        RecruiterMetrics(
            recruiter_id=row.id,
            recruiter_name=row.full_name,
            metrics=values.get(row.id) or queries.complete_metrics(Metrics()),
        )
        for row in session.execute(users.order_by(User.full_name, User.id))
    ]
    if None in values:
        items.append(RecruiterMetrics(recruiter_id=None, recruiter_name=None, metrics=values[None]))
    return RecruitersReport(period=period, items=items)


def recruiters(session: Session, actor: User, params: ReportInput) -> RecruitersReport:
    start, end, filters, period = queries.prepare(session, actor, params)
    return recruiter_rows(session, start, end, filters, period)


def rejections(session: Session, actor: User, params: ReportInput) -> RejectionsReport:
    start, end, filters, period = queries.prepare(session, actor, params)
    total, unclassified, items = queries.rejection_reasons(session, start, end, filters)
    return RejectionsReport(period=period, total=total, unclassified=unclassified, items=items)


def sources(
    session: Session, actor: User, params: SourcesReportInput, *, now: datetime | None = None
) -> SourcesReport:
    authorize(actor, "mailbox.view")
    report_input = ReportInput.model_validate({"from": params.from_date, "to": params.to_date})
    start, end, _, period = queries.prepare(session, actor, report_input, now=now)
    total_processed, total_ignored, items = queries.inbound_sources(session, actor, start, end)
    return SourcesReport(
        period=period,
        total_processed=total_processed,
        total_ignored=total_ignored,
        items=items,
    )


def hiring_units(session: Session, actor: User, params: ReportInput) -> HiringUnitsReport:
    start, end, filters, period = queries.prepare(session, actor, params)
    return HiringUnitsReport(
        period=period,
        items=queries.hiring_units_breakdown(session, start, end, filters),
    )
