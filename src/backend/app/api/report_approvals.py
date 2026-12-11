from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Query, Response

from app.api.dependencies import DB, CurrentUser
from app.schemas.report_approvals import (
    ApproveReport,
    CreateReport,
    EditReport,
    ReportDetail,
    ReportList,
    ReportOptions,
    ReportRevision,
    RetryReportDelivery,
)
from app.services import report_approvals as service

router = APIRouter(prefix="/report-drafts", tags=["report-drafts"])


@router.get("", response_model=ReportList)
def list_drafts(
    response: Response,
    session: DB,
    actor: CurrentUser,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
):
    response.headers["Cache-Control"] = "no-store"
    return service.list_drafts(session, actor, page=page, page_size=page_size)


@router.get("/options", response_model=ReportOptions)
def options(response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.options(session, actor)


@router.post("", response_model=ReportDetail, status_code=202)
def create(body: CreateReport, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.create(session, actor, body)


@router.get("/{report_id}", response_model=ReportDetail)
def detail(report_id: UUID, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.detail(session, actor, report_id)


@router.patch("/{report_id}", response_model=ReportDetail)
def edit(report_id: UUID, body: EditReport, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.edit(session, actor, report_id, body)


@router.post("/{report_id}/regenerate", response_model=ReportDetail, status_code=202)
def regenerate(
    report_id: UUID, body: ReportRevision, response: Response, session: DB, actor: CurrentUser
):
    response.headers["Cache-Control"] = "no-store"
    return service.regenerate(session, actor, report_id, body.expected_revision)


@router.post("/{report_id}/approve", response_model=ReportDetail)
def approve(
    report_id: UUID, body: ApproveReport, response: Response, session: DB, actor: CurrentUser
):
    response.headers["Cache-Control"] = "no-store"
    return service.approve(session, actor, report_id, body)


@router.post("/{report_id}/retry", response_model=ReportDetail)
def retry(
    report_id: UUID, body: RetryReportDelivery, response: Response, session: DB, actor: CurrentUser
):
    response.headers["Cache-Control"] = "no-store"
    return service.retry(session, actor, report_id, body.delivery_id)
