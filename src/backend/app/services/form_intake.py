"""Opt-in CV form intake service (T42 / W6).

Disabled by default (`INTEGRATION_CV_INTAKE_ENABLED=false`). Requires explicit
legal approval under Law 91/2025/QH15 & Decree 356/2025/ND-CP before enabling
with real candidate submissions.
"""

import hashlib
import hmac
import logging
import re
from datetime import UTC, datetime, timedelta
from pathlib import PurePosixPath
from uuid import UUID
from zoneinfo import ZoneInfo

from pydantic import BaseModel
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.errors import AppError
from app.core.permissions import authorize
from app.models.candidates import CvFile
from app.models.enums import ActivityType, CandidateSource, JobStatus, ProcessingStatus
from app.models.jobs import Job
from app.models.users import User
from app.services.activity import log_activity
from app.services.applications import eligible_candidate
from app.services.audit import record_audit
from app.services.cv_files import QUEUE_ERROR
from app.services.cv_validation import validate_file
from app.storage import Storage, StorageError
from app.workers.tasks import process_cv_file

logger = logging.getLogger(__name__)
MAX_CONSENT_AGE_DAYS = 30
FORM_INTAKE_LOCK_NS = 0x4649
_SAFE_TOKEN_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$", re.ASCII)


class FormCvIntakeResponse(BaseModel):
    cv_file_id: UUID
    status: ProcessingStatus
    deduplicated: bool


def idempotency_digest(raw_key: str, settings: Settings) -> str:
    return hmac.new(
        settings.secret_key.get_secret_value().encode("utf-8"),
        ("form-intake:" + raw_key).encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()


def _clean_single_line(value: str | None, *, max_length: int, code: str, message: str) -> str:
    if not isinstance(value, str):
        raise AppError(code, message, 422)
    cleaned = value.strip()
    if (
        not cleaned
        or len(cleaned) > max_length
        or any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned)
    ):
        raise AppError(code, message, 422)
    return cleaned


def parse_consent_fields(
    *,
    raw_accepted: object,
    raw_consent_at: object,
    raw_version: object,
    raw_note: object,
    raw_source_form: object,
    raw_idempotency_key: str | None,
    settings: Settings,
    now: datetime,
) -> tuple[datetime, str, str, str, str | None]:
    if not isinstance(raw_accepted, str) or raw_accepted.strip().lower() != "true":
        raise AppError(
            "CONSENT_REQUIRED",
            "Ứng viên phải đồng ý xử lý dữ liệu cá nhân trước khi nộp CV.",
            422,
        )
    if not isinstance(raw_consent_at, str) or not raw_consent_at.strip():
        raise AppError("INVALID_CONSENT", "Thời điểm đồng ý không hợp lệ.", 422)
    try:
        parsed_at = datetime.fromisoformat(raw_consent_at.strip().replace("Z", "+00:00"))
    except ValueError:
        raise AppError("INVALID_CONSENT", "Thời điểm đồng ý không hợp lệ.", 422) from None
    if parsed_at.tzinfo is None or parsed_at.utcoffset() is None:
        raise AppError("INVALID_CONSENT", "Thời điểm đồng ý phải kèm múi giờ.", 422)
    consent_utc = parsed_at.astimezone(UTC)
    tz = ZoneInfo(settings.tz)
    oldest_day = now.astimezone(tz).date() - timedelta(days=MAX_CONSENT_AGE_DAYS)
    if consent_utc > now or consent_utc.astimezone(tz).date() < oldest_day:
        raise AppError(
            "INVALID_CONSENT",
            "Thời điểm đồng ý không hợp lệ hoặc đã quá 30 ngày.",
            422,
        )
    version = _clean_single_line(
        raw_version if isinstance(raw_version, str) else None,
        max_length=64,
        code="INVALID_CONSENT",
        message="Phiên bản điều khoản đồng ý không hợp lệ.",
    )
    if _SAFE_TOKEN_RE.fullmatch(version) is None:
        raise AppError(
            "INVALID_CONSENT", "Phiên bản điều khoản đồng ý chỉ gồm chữ, số, ., _, -.", 422
        )
    note = _clean_single_line(
        raw_note if isinstance(raw_note, str) else None,
        max_length=500,
        code="INVALID_CONSENT",
        message="Ghi chú bằng chứng đồng ý không hợp lệ.",
    )
    if raw_source_form is None or (
        isinstance(raw_source_form, str) and not raw_source_form.strip()
    ):
        source_form = "form"
    else:
        source_form = _clean_single_line(
            raw_source_form if isinstance(raw_source_form, str) else None,
            max_length=64,
            code="VALIDATION_ERROR",
            message="Tên biểu mẫu nguồn không hợp lệ.",
        )
        if _SAFE_TOKEN_RE.fullmatch(source_form) is None:
            raise AppError("VALIDATION_ERROR", "Tên biểu mẫu nguồn chỉ gồm chữ, số, ., _, -.", 422)
    idem_hash: str | None = None
    if raw_idempotency_key is not None and raw_idempotency_key != "":
        cleaned_key = raw_idempotency_key.strip()
        if (
            not cleaned_key
            or len(cleaned_key) > 128
            or not cleaned_key.isascii()
            or any(ord(ch) <= 32 or ord(ch) == 127 for ch in cleaned_key)
        ):
            raise AppError("VALIDATION_ERROR", "Khóa chống gửi trùng không hợp lệ.", 422)
        idem_hash = idempotency_digest(cleaned_key, settings)
    return consent_utc, version, note, source_form, idem_hash


def _assert_existing_accessible(
    session: Session, sponsor: User, existing: CvFile, job_id: UUID | None
) -> None:
    if existing.deleted_at is not None:
        raise AppError("DUPLICATE_CV", "Tệp CV này không thể tái sử dụng.", 409)
    if existing.candidate_id is not None:
        eligible_candidate(session, existing.candidate_id)
    if existing.review_candidate_id is not None:
        eligible_candidate(session, existing.review_candidate_id)
    if not (
        existing.source == CandidateSource.form and job_id is not None and existing.job_id == job_id
    ):
        authorize(sponsor, "cv_files.view", existing, session=session)


def _record_intake_audit(
    session: Session,
    *,
    sponsor_id: UUID,
    cv_file_id: UUID,
    ip: str | None,
    has_job: bool,
    consent_version: str | None,
    deduplicated: bool,
    consent_persisted: bool,
) -> None:
    # Metadata only: never log filename, CV content, consent_note, or idempotency key.
    record_audit(
        session,
        actor_id=sponsor_id,
        action="integration.cv_uploaded",
        entity="cv_file",
        entity_id=cv_file_id,
        ip=ip,
        details={
            "has_job": has_job,
            "consent_version": consent_version,
            "deduplicated": deduplicated,
            "consent_persisted": consent_persisted,
        },
    )


def _dispatch_or_fail(session: Session, cv_file_id: UUID) -> None:
    try:
        process_cv_file.delay(str(cv_file_id))
    except Exception:
        logger.error("CV form intake queue dispatch failed", extra={"cv_file_id": str(cv_file_id)})
        session.execute(
            update(CvFile)
            .where(
                CvFile.id == cv_file_id,
                CvFile.status == ProcessingStatus.pending,
                CvFile.deleted_at.is_(None),
            )
            .values(
                status=ProcessingStatus.failed,
                error=QUEUE_ERROR,
                processing_code="CV_QUEUE_FAILED",
            )
        )
        session.commit()
        raise AppError("SERVICE_UNAVAILABLE", QUEUE_ERROR, 503) from None


def ingest_form_cv(
    session: Session,
    sponsor: User,
    storage: Storage,
    settings: Settings,
    *,
    data: bytes,
    filename: str,
    job_id: UUID | None,
    consent_at: datetime,
    consent_version: str,
    consent_note: str,
    source_form: str,
    idempotency_hash: str | None,
    ip: str | None = None,
) -> FormCvIntakeResponse:
    if not settings.integration_cv_intake_enabled:
        raise AppError("FORBIDDEN", "Chưa bật nhận CV qua tích hợp.", 403)
    authorize(sponsor, "cv_files.upload")
    if job_id is not None:
        job = session.get(Job, job_id)
        if job is None:
            raise AppError("NOT_FOUND", "Không tìm thấy vị trí tuyển dụng.", 404)
        authorize(sponsor, "jobs.manage", job, session=session)
        if job.status != JobStatus.open:
            raise AppError("JOB_NOT_OPEN", "Chỉ có thể nhận CV cho vị trí đang mở tuyển.", 409)
    clean_name = PurePosixPath(filename.replace("\\", "/")).name
    clean_name = "".join(ch for ch in clean_name if ch.isprintable()).strip()
    mime, digest = validate_file(data, clean_name)

    if idempotency_hash is not None:
        idem_lock = int.from_bytes(bytes.fromhex(idempotency_hash)[:4], "big", signed=True)
        session.execute(select(func.pg_advisory_xact_lock(FORM_INTAKE_LOCK_NS, idem_lock)))
        existing_idem = session.scalar(
            select(CvFile).where(CvFile.intake_idempotency_hash == idempotency_hash)
        )
        if existing_idem is not None:
            _assert_existing_accessible(session, sponsor, existing_idem, job_id)
            if existing_idem.job_id != job_id or existing_idem.sha256 != digest:
                raise AppError("IDEMPOTENCY_CONFLICT", "Khóa chống gửi trùng đã được sử dụng.", 409)
            retry_publish = (
                existing_idem.status == ProcessingStatus.failed
                and existing_idem.error == QUEUE_ERROR
            )
            if retry_publish:
                existing_idem.status = ProcessingStatus.pending
                existing_idem.error = None
                existing_idem.processing_code = None
            file_id = existing_idem.id
            status = existing_idem.status
            _record_intake_audit(
                session,
                sponsor_id=sponsor.id,
                cv_file_id=file_id,
                ip=ip,
                has_job=existing_idem.job_id is not None,
                consent_version=existing_idem.intake_consent_version,
                deduplicated=True,
                consent_persisted=False,
            )
            session.commit()
            if retry_publish:
                _dispatch_or_fail(session, file_id)
            return FormCvIntakeResponse(cv_file_id=file_id, status=status, deduplicated=True)

    # Share the same SHA-256 advisory lock namespace as T07 manual uploads.
    sha_lock = int.from_bytes(bytes.fromhex(digest)[:8], "big", signed=True)
    session.execute(select(func.pg_advisory_xact_lock(sha_lock)))
    existing = session.scalar(select(CvFile).where(CvFile.sha256 == digest))
    if existing is not None:
        _assert_existing_accessible(session, sponsor, existing, job_id)
        if existing.source != CandidateSource.form or existing.job_id != job_id:
            raise AppError(
                "DUPLICATE_CV",
                "Tệp CV này đã tồn tại từ nguồn hoặc vị trí khác; cần HR kiểm tra thủ công.",
                409,
            )
        retry_publish = existing.status == ProcessingStatus.failed and existing.error == QUEUE_ERROR
        if retry_publish:
            existing.status = ProcessingStatus.pending
            existing.error = None
            existing.processing_code = None
        file_id = existing.id
        status = existing.status
        _record_intake_audit(
            session,
            sponsor_id=sponsor.id,
            cv_file_id=file_id,
            ip=ip,
            has_job=existing.job_id is not None,
            consent_version=existing.intake_consent_version,
            deduplicated=True,
            consent_persisted=False,
        )
        session.commit()
        if retry_publish:
            _dispatch_or_fail(session, file_id)
        return FormCvIntakeResponse(cv_file_id=file_id, status=status, deduplicated=True)

    try:
        storage_key = storage.put(data, mime)
    except StorageError:
        raise AppError("STORAGE_UNAVAILABLE", "Không thể lưu tệp. Vui lòng thử lại.", 503) from None

    cv_file = CvFile(
        storage_key=storage_key,
        original_filename=clean_name[:255] or "cv",
        mime_type=mime,
        size_bytes=len(data),
        sha256=digest,
        source=CandidateSource.form,
        uploaded_by=None,
        job_id=job_id,
        status=ProcessingStatus.pending,
        intake_consent_at=consent_at,
        intake_consent_version=consent_version,
        intake_consent_note=consent_note,
        intake_source_form=source_form,
        intake_idempotency_hash=idempotency_hash,
    )
    session.add(cv_file)
    try:
        session.flush()
        log_activity(
            session,
            type=ActivityType.cv_uploaded,
            actor_id=None,
            job_id=job_id,
            payload={"cv_file_id": str(cv_file.id), "source": CandidateSource.form.value},
        )
        _record_intake_audit(
            session,
            sponsor_id=sponsor.id,
            cv_file_id=cv_file.id,
            ip=ip,
            has_job=job_id is not None,
            consent_version=consent_version,
            deduplicated=False,
            consent_persisted=True,
        )
        file_id = cv_file.id
        session.commit()
    except Exception:
        session.rollback()
        try:
            storage.delete(storage_key)
        except StorageError:
            logger.error("Form intake cleanup failed")
        raise

    _dispatch_or_fail(session, file_id)
    return FormCvIntakeResponse(
        cv_file_id=file_id, status=ProcessingStatus.pending, deduplicated=False
    )
