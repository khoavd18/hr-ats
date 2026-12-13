from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response

from app.api.cv_files import client_ip
from app.api.dependencies import DB, Config, CurrentUser
from app.models.enums import AiLevel, ApplicationStage, CandidateSource, JobStatus
from app.schemas.core import HiringUnitRead
from app.schemas.email import (
    BulkEmailPreviewInput,
    BulkEmailPreviewResponse,
    BulkEmailSendInput,
    BulkEmailSendResponse,
)
from app.schemas.jobs import (
    HiringUnitCreate,
    HiringUnitList,
    HiringUnitPatch,
    JobCreate,
    JobList,
    JobMembersInput,
    JobOptions,
    JobPatch,
    JobResponse,
)
from app.schemas.pipeline import BulkMoveInput, BulkStageResponse, BulkUndoInput, JobPipeline
from app.schemas.publications import PublicationList, PublicationRead, PublishChannel
from app.schemas.ranking import ApplicationRanking
from app.services import email_messages, jobs, pipeline, publications, ranking
from app.services import export as job_export


def no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(tags=["jobs"], dependencies=[Depends(no_store)])
Page = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]


@router.get("/hiring-units", response_model=HiringUnitList)
def list_units(session: DB, actor: CurrentUser, page: Page = 1, page_size: PageSize = 20):
    return jobs.list_units(session, actor, page, page_size)


@router.post("/hiring-units", response_model=HiringUnitRead, status_code=201)
def create_unit(data: HiringUnitCreate, session: DB, actor: CurrentUser):
    return jobs.save_unit(session, actor, data)


@router.patch("/hiring-units/{unit_id}", response_model=HiringUnitRead)
def update_unit(unit_id: UUID, data: HiringUnitPatch, session: DB, actor: CurrentUser):
    return jobs.save_unit(session, actor, data, unit_id)


@router.get("/jobs/options", response_model=JobOptions)
def options(session: DB, actor: CurrentUser):
    return jobs.options(session, actor)


@router.get("/jobs", response_model=JobList)
def list_jobs(
    session: DB,
    actor: CurrentUser,
    page: Page = 1,
    page_size: PageSize = 20,
    status: JobStatus | None = None,
    owner_id: UUID | None = None,
    q: Annotated[str, Query(max_length=200)] = "",
):
    return jobs.list_jobs(session, actor, page, page_size, status, owner_id, q)


@router.post("/jobs", response_model=JobResponse, status_code=201)
def create_job(data: JobCreate, session: DB, actor: CurrentUser, settings: Config):
    return jobs.save_job(session, actor, data, settings)


@router.get("/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: UUID, session: DB, actor: CurrentUser):
    return jobs.response(session, jobs.get_job(session, actor, job_id))


@router.post("/jobs/{job_id}/clone", response_model=JobResponse, status_code=201)
def clone_job(job_id: UUID, request: Request, session: DB, actor: CurrentUser, settings: Config):
    return jobs.clone_job(session, actor, job_id, settings, ip=client_ip(request))


@router.get("/jobs/{job_id}/applications", response_model=ApplicationRanking)
def list_applications(
    job_id: UUID,
    session: DB,
    actor: CurrentUser,
    page: Page = 1,
    page_size: PageSize = 20,
    stage: ApplicationStage | None = None,
    ai_level: AiLevel | None = None,
    source: CandidateSource | None = None,
    q: Annotated[str, Query(max_length=200)] = "",
    sort: Literal["ai_score", "created_at"] = "ai_score",
):
    return ranking.list_applications(
        session, actor, job_id, page, page_size, stage, ai_level, q, sort, source=source
    )


@router.post("/jobs/{job_id}/applications/bulk-move", response_model=BulkStageResponse)
def bulk_move_applications(job_id: UUID, data: BulkMoveInput, session: DB, actor: CurrentUser):
    return pipeline.bulk_move(session, actor, job_id, data)


@router.post("/jobs/{job_id}/applications/bulk-undo", response_model=BulkStageResponse)
def bulk_undo_applications(job_id: UUID, data: BulkUndoInput, session: DB, actor: CurrentUser):
    return pipeline.bulk_undo(session, actor, job_id, data)


@router.post("/jobs/{job_id}/emails/bulk-preview", response_model=BulkEmailPreviewResponse)
def bulk_email_preview(
    job_id: UUID,
    data: BulkEmailPreviewInput,
    response: Response,
    session: DB,
    actor: CurrentUser,
    settings: Config,
):
    response.headers["X-Content-Type-Options"] = "nosniff"
    return email_messages.bulk_preview(session, actor, job_id, data, settings)


@router.post(
    "/jobs/{job_id}/emails/bulk-send", response_model=BulkEmailSendResponse, status_code=202
)
def bulk_email_send(
    job_id: UUID,
    data: BulkEmailSendInput,
    request: Request,
    response: Response,
    session: DB,
    actor: CurrentUser,
    settings: Config,
):
    response.headers["X-Content-Type-Options"] = "nosniff"
    return email_messages.bulk_send(session, actor, job_id, data, settings, ip=client_ip(request))


@router.get("/jobs/{job_id}/export.xlsx")
def export_ranking(
    job_id: UUID,
    request: Request,
    session: DB,
    actor: CurrentUser,
    source: CandidateSource | None = None,
):
    content, filename = job_export.export_job(
        session, actor, job_id, client_ip(request), source=source
    )
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.get("/jobs/{job_id}/pipeline", response_model=JobPipeline)
def job_pipeline(job_id: UUID, session: DB, actor: CurrentUser):
    return pipeline.for_job(session, actor, job_id)


@router.patch("/jobs/{job_id}", response_model=JobResponse)
def update_job(job_id: UUID, data: JobPatch, session: DB, actor: CurrentUser, settings: Config):
    return jobs.save_job(session, actor, data, settings, job_id)


@router.put("/jobs/{job_id}/members", response_model=JobResponse)
def replace_members(job_id: UUID, data: JobMembersInput, session: DB, actor: CurrentUser):
    return jobs.replace_members(session, actor, job_id, data.user_ids)


@router.get("/jobs/{job_id}/publications", response_model=PublicationList)
def list_publications(job_id: UUID, session: DB, actor: CurrentUser):
    return publications.list_publications(session, actor, job_id)


@router.post("/jobs/{job_id}/publications/{channel}/publish", response_model=PublicationRead)
def publish_job(
    job_id: UUID,
    channel: PublishChannel,
    request: Request,
    session: DB,
    actor: CurrentUser,
):
    return publications.request_publish(session, actor, job_id, channel, ip=client_ip(request))


@router.post("/jobs/{job_id}/publications/{channel}/unpublish", response_model=PublicationRead)
def unpublish_job(
    job_id: UUID,
    channel: PublishChannel,
    request: Request,
    session: DB,
    actor: CurrentUser,
):
    return publications.request_unpublish(session, actor, job_id, channel, ip=client_ip(request))
