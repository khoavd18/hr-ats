from typing import Annotated

from fastapi import APIRouter, Query, Response

from app.api.dependencies import DB, CurrentUser
from app.reports import service
from app.reports.export import (
    export_hiring_units_report,
    export_rejections_report,
    export_report,
    export_sources_report,
)
from app.schemas.reports import (
    AgreementReport,
    FunnelReport,
    HiringUnitsReport,
    RecruitersReport,
    RejectionsReport,
    ReportInput,
    SourcesReport,
    SourcesReportInput,
    SummaryReport,
)

router = APIRouter(prefix="/reports", tags=["reports"])
Params = Annotated[ReportInput, Query()]
SourceParams = Annotated[SourcesReportInput, Query()]
XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/summary", response_model=SummaryReport)
def summary(params: Params, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.summary(session, actor, params)


@router.get("/funnel", response_model=FunnelReport)
def funnel(params: Params, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.funnel(session, actor, params)


@router.get("/recruiters", response_model=RecruitersReport)
def recruiters(params: Params, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.recruiters(session, actor, params)


@router.get("/ai-agreement", response_model=AgreementReport)
def ai_agreement(params: Params, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.agreement(session, actor, params)


@router.get("/rejections", response_model=RejectionsReport)
def rejections(params: Params, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.rejections(session, actor, params)


@router.get(
    "/rejections/export.xlsx",
    response_class=Response,
    responses={200: {"content": {XLSX: {"schema": {"type": "string", "format": "binary"}}}}},
)
def export_rejections(params: Params, session: DB, actor: CurrentUser) -> Response:
    content, filename = export_rejections_report(session, actor, params)
    return Response(
        content=content,
        media_type=XLSX,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.get("/sources", response_model=SourcesReport)
def sources(params: SourceParams, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    return service.sources(session, actor, params)


@router.get(
    "/sources/export.xlsx",
    response_class=Response,
    responses={200: {"content": {XLSX: {"schema": {"type": "string", "format": "binary"}}}}},
)
def export_sources(params: SourceParams, session: DB, actor: CurrentUser) -> Response:
    content, filename = export_sources_report(session, actor, params)
    return Response(
        content=content,
        media_type=XLSX,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.get("/hiring-units", response_model=HiringUnitsReport)
def hiring_units(params: Params, response: Response, session: DB, actor: CurrentUser):
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return service.hiring_units(session, actor, params)


@router.get(
    "/hiring-units/export.xlsx",
    response_class=Response,
    responses={200: {"content": {XLSX: {"schema": {"type": "string", "format": "binary"}}}}},
)
def export_hiring_units(params: Params, session: DB, actor: CurrentUser) -> Response:
    content, filename = export_hiring_units_report(session, actor, params)
    return Response(
        content=content,
        media_type=XLSX,
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )


@router.get(
    "/export.xlsx",
    response_class=Response,
    responses={200: {"content": {XLSX: {"schema": {"type": "string", "format": "binary"}}}}},
)
def export(params: Params, session: DB, actor: CurrentUser) -> Response:
    content, filename = export_report(session, actor, params)
    return Response(
        content=content,
        media_type=XLSX,
        headers={
            "Cache-Control": "no-store",
            "Content-Disposition": f'attachment; filename="{filename}"',
        },
    )
