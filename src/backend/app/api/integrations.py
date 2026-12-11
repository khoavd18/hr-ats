from datetime import UTC, datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from python_multipart.exceptions import MultipartParseError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.exceptions import HTTPException
from starlette.formparsers import MultiPartException

from app.api.cv_files import FileStorage, client_ip
from app.api.dependencies import DB, Config
from app.api.rate_limits import LimitRedis
from app.api.upload_parser import parse_upload
from app.core.errors import AppError
from app.core.logging import redact
from app.core.rate_limit import check_limit
from app.models import User
from app.reports import service as reports
from app.schemas.calendar import CalendarReceipt, CalendarSnapshot
from app.schemas.publications import PublicationReceipt, PublicationSnapshot, PublishChannel
from app.schemas.reports import ReportInput, SummaryReport
from app.schemas.tasks import TaskCreate
from app.services import calendar_sync, form_intake, publications, report_delivery, tasks
from app.services.audit import record_audit
from app.services.cv_validation import MAX_FILE_BYTES
from app.services.integration_tokens import ServiceScope, authenticate_token

router = APIRouter(prefix="/integrations", tags=["integrations"])
bearer = HTTPBearer(auto_error=False)


class CreatedTask(BaseModel):
    task_id: UUID


def require_scope(scope: ServiceScope):
    def authorize(
        credential: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
        session: DB,
        settings: Config,
        redis: LimitRedis,
    ) -> User:
        if credential is None:
            raise AppError("INVALID_SERVICE_TOKEN", "Cần token dịch vụ hợp lệ.", 401)
        token, sponsor = authenticate_token(session, credential.credentials)
        token_id = token.id
        check_limit(
            redis,
            settings,
            "integration",
            str(token_id),
            settings.integration_rate_limit_per_minute,
        )
        allowed = scope in token.scopes and (
            scope != "cv:upload" or settings.integration_cv_intake_enabled
        )
        record_audit(
            session,
            actor_id=sponsor.id,
            action="integration.access",
            entity="integration_token",
            entity_id=token_id,
            details={"scope": scope, "authorized": allowed},
        )
        session.commit()
        if not allowed:
            raise AppError("FORBIDDEN", "Token dịch vụ không có quyền thực hiện thao tác này.", 403)
        return sponsor

    return authorize


CreateTaskSponsor = Annotated[User, Depends(require_scope("tasks:create"))]
SummarySponsor = Annotated[User, Depends(require_scope("reports:summary"))]
CalendarSponsor = Annotated[User, Depends(require_scope("calendar:sync"))]
ReportSponsor = Annotated[User, Depends(require_scope("reports:deliver"))]
PublishSponsor = Annotated[User, Depends(require_scope("jobs:publish"))]
CvUploadSponsor = Annotated[User, Depends(require_scope("cv:upload"))]

_FORM_INTAKE_FIELDS = frozenset(
    {
        "file",
        "consent_accepted",
        "consent_at",
        "consent_version",
        "consent_note",
        "source_form",
        "job_id",
        "idempotency_key",
    }
)


@router.post("/reports/{report_id}/claim", response_model=report_delivery.ClaimedReport)
def claim_report(
    report_id: UUID,
    body: report_delivery.ReportClaim,
    response: Response,
    session: DB,
    sponsor: ReportSponsor,
):
    response.headers["Cache-Control"] = "no-store"
    return report_delivery.claim(session, sponsor, report_id, body)


@router.post("/reports/{report_id}/receipt")
def report_receipt(
    report_id: UUID,
    body: report_delivery.ReportReceipt,
    response: Response,
    session: DB,
    sponsor: ReportSponsor,
):
    response.headers["Cache-Control"] = "no-store"
    return {"applied": report_delivery.receipt(session, sponsor, report_id, body)}


@router.get("/calendar/interviews/{interview_id}", response_model=CalendarSnapshot)
def calendar_snapshot(
    interview_id: UUID, response: Response, session: DB, sponsor: CalendarSponsor
):
    response.headers["Cache-Control"] = "no-store"
    return calendar_sync.snapshot(session, sponsor, interview_id)


@router.post("/calendar/interviews/{interview_id}/receipt")
def calendar_receipt(
    interview_id: UUID,
    body: CalendarReceipt,
    response: Response,
    session: DB,
    sponsor: CalendarSponsor,
) -> dict[str, bool]:
    response.headers["Cache-Control"] = "no-store"
    return {"applied": calendar_sync.receive(session, sponsor, interview_id, body)}


@router.get("/publications/{job_id}/{channel}", response_model=PublicationSnapshot)
def publication_snapshot(
    job_id: UUID,
    channel: PublishChannel,
    response: Response,
    session: DB,
    sponsor: PublishSponsor,
):
    response.headers["Cache-Control"] = "no-store"
    return publications.snapshot(session, sponsor, job_id, channel)


@router.post("/publications/{job_id}/{channel}/receipt")
def publication_receipt(
    job_id: UUID,
    channel: PublishChannel,
    body: PublicationReceipt,
    response: Response,
    session: DB,
    sponsor: PublishSponsor,
) -> dict[str, bool]:
    response.headers["Cache-Control"] = "no-store"
    return {"applied": publications.receive_receipt(session, sponsor, job_id, channel, body)}


@router.post("/tasks", response_model=CreatedTask, status_code=201)
def create_task(body: TaskCreate, response: Response, session: DB, sponsor: CreateTaskSponsor):
    if redact({"title": body.title, "note": body.description}) != {
        "title": body.title,
        "note": body.description,
    }:
        raise AppError("VALIDATION_ERROR", "Thông tin việc không hợp lệ.", 422)
    response.headers["Cache-Control"] = "no-store"
    return CreatedTask(task_id=tasks.create_task(session, sponsor, body).id)


@router.get("/reports/summary", response_model=SummaryReport)
def summary(
    params: Annotated[ReportInput, Query()],
    response: Response,
    session: DB,
    sponsor: SummarySponsor,
):
    response.headers["Cache-Control"] = "no-store"
    return reports.summary(session, sponsor, params)


@router.post("/cv-files", response_model=form_intake.FormCvIntakeResponse, status_code=201)
async def intake_form_cv(
    request: Request,
    response: Response,
    session: DB,
    settings: Config,
    storage: FileStorage,
    sponsor: CvUploadSponsor,
) -> form_intake.FormCvIntakeResponse:
    """Opt-in CV intake from external forms (T42 / W6); denied 403 unless explicitly enabled."""
    response.headers["Cache-Control"] = "no-store"
    if not settings.integration_cv_intake_enabled:
        raise AppError("FORBIDDEN", "Chưa bật nhận CV qua tích hợp.", 403)
    try:
        form = await parse_upload(
            request,
            max_files=1,
            max_fields=7,
            max_part_size=2048,
            max_batch_bytes=MAX_FILE_BYTES + 256 * 1024,
        )
    except (HTTPException, MultipartParseError, MultiPartException):
        raise AppError("VALIDATION_ERROR", "Dữ liệu biểu mẫu nộp CV không hợp lệ.", 422) from None
    try:
        files = form.getlist("file")
        if (
            len(files) != 1
            or not isinstance(files[0], UploadFile)
            or set(form) - _FORM_INTAKE_FIELDS
            or any(len(form.getlist(key)) != 1 for key in form)
        ):
            raise AppError("VALIDATION_ERROR", "Dữ liệu biểu mẫu nộp CV không hợp lệ.", 422)
        raw_job = form.get("job_id")
        if raw_job is None or (isinstance(raw_job, str) and not raw_job.strip()):
            job_id: UUID | None = None
        elif isinstance(raw_job, str):
            try:
                job_id = UUID(raw_job.strip())
            except ValueError:
                raise AppError("VALIDATION_ERROR", "Vị trí tuyển dụng không hợp lệ.", 422) from None
        else:
            raise AppError("VALIDATION_ERROR", "Vị trí tuyển dụng không hợp lệ.", 422)
        idem_headers = request.headers.getlist("idempotency-key")
        if len(idem_headers) > 1:
            raise AppError("VALIDATION_ERROR", "Không được gửi trùng header Idempotency-Key.", 422)
        header_idem = idem_headers[0] if idem_headers else None
        form_idem_raw = form.get("idempotency_key")
        if form_idem_raw is not None and not isinstance(form_idem_raw, str):
            raise AppError("VALIDATION_ERROR", "Khóa chống gửi trùng không hợp lệ.", 422)
        if (
            header_idem is not None
            and form_idem_raw is not None
            and header_idem.strip() != form_idem_raw.strip()
        ):
            raise AppError("VALIDATION_ERROR", "Khóa chống gửi trùng không khớp.", 422)
        raw_idem = header_idem if header_idem is not None else form_idem_raw
        consent_at, version, note, source_form, idem_hash = form_intake.parse_consent_fields(
            raw_accepted=form.get("consent_accepted"),
            raw_consent_at=form.get("consent_at"),
            raw_version=form.get("consent_version"),
            raw_note=form.get("consent_note"),
            raw_source_form=form.get("source_form"),
            raw_idempotency_key=raw_idem,
            settings=settings,
            now=datetime.now(UTC),
        )
        upload = files[0]
        data = await upload.read(MAX_FILE_BYTES + 1)
        return await run_in_threadpool(
            form_intake.ingest_form_cv,
            session,
            sponsor,
            storage,
            settings,
            data=data,
            filename=upload.filename or "cv",
            job_id=job_id,
            consent_at=consent_at,
            consent_version=version,
            consent_note=note,
            source_form=source_form,
            idempotency_hash=idem_hash,
            ip=client_ip(request),
        )
    finally:
        await form.close()
