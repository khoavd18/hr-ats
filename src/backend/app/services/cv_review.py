"""Human review never makes attachment contact claims into authorization."""

import logging
from datetime import UTC, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from hr_ats_ai.redact import redact_contacts
from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.permissions import authorize
from app.models import Candidate, CvFile, Job, JobMember, User, UserRole
from app.models.enums import ProcessingStatus
from app.schemas.cv_review import (
    IdentityCheck,
    IdentityMatch,
    ReviewAccepted,
    ReviewDetail,
    ReviewItem,
    ReviewList,
    ReviewReason,
    ReviewRetry,
)
from app.services.applications import eligible_candidate
from app.services.audit import record_audit
from app.services.dedupe import IdentityConflict, match_candidate
from app.services.erasure import erased_before

logger = logging.getLogger(__name__)


def reason_for(file: CvFile) -> ReviewReason:
    code = file.processing_code or ""
    if code in {"CV_IDENTITY_REVIEW_REQUIRED", "CV_IDENTITY_CONFLICT", "CV_REVIEW_FORBIDDEN"}:
        return "identity"
    if code == "CV_PRIVACY_REVIEW_REQUIRED":
        return "privacy"
    if code == "CV_EXTRACTION_FAILED":
        return "unreadable"
    return "processing"


def _item(file: CvFile, job_title: str | None) -> ReviewItem:
    return ReviewItem(
        id=file.id,
        original_filename=file.original_filename,
        mime_type=file.mime_type,
        size_bytes=file.size_bytes,
        created_at=file.created_at,
        job_id=file.job_id,
        job_title=job_title,
        source=file.source.value,
        reason=reason_for(file),
        status=file.status,
        review_revision=file.review_revision,
    )


def list_files(
    session: Session, actor: User, *, page: int, page_size: int, reason: ReviewReason | None
) -> ReviewList:
    authorize(actor, "cv_files.upload")
    today = datetime.now(ZoneInfo(get_settings().tz)).date()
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
    query = select(CvFile).where(
        CvFile.status == ProcessingStatus.failed,
        CvFile.deleted_at.is_(None),
        CvFile.storage_key.is_not(None),
        or_(CvFile.candidate_id.is_(None), eligible),
        or_(CvFile.review_candidate_id.is_(None), target_eligible),
    )
    if actor.role == UserRole.recruiter:
        membership = exists(
            select(JobMember.id).where(
                JobMember.job_id == Job.id,
                JobMember.user_id == actor.id,
            )
        )
        owned_job = select(Job.id).where(or_(Job.owner_id == actor.id, membership))
        query = query.where(
            or_(
                CvFile.job_id.in_(owned_job),
                (CvFile.job_id.is_(None) & (CvFile.uploaded_by == actor.id)),
            )
        )
    if reason is not None:
        codes = {
            "identity": [
                "CV_IDENTITY_REVIEW_REQUIRED",
                "CV_IDENTITY_CONFLICT",
                "CV_REVIEW_FORBIDDEN",
            ],
            "privacy": ["CV_PRIVACY_REVIEW_REQUIRED"],
            "unreadable": ["CV_EXTRACTION_FAILED"],
        }
        selected = [code for group in codes.values() for code in group]
        query = query.where(
            or_(CvFile.processing_code.is_(None), CvFile.processing_code.not_in(selected))
            if reason == "processing"
            else CvFile.processing_code.in_(codes[reason])
        )
    total = session.scalar(select(func.count()).select_from(query.subquery())) or 0
    files = list(
        session.scalars(
            query.order_by(CvFile.created_at, CvFile.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    )
    titles: dict[UUID, str] = {
        job_id: title
        for job_id, title in session.execute(
            select(Job.id, Job.title).where(
                Job.id.in_([file.job_id for file in files if file.job_id])
            )
        )
    }
    return ReviewList(
        items=[_item(file, titles.get(file.job_id) if file.job_id else None) for file in files],
        total=total,
        page=page,
        page_size=page_size,
    )


def _read_file(session: Session, actor: User, file_id: UUID, *, lock: bool = False) -> CvFile:
    # Local import avoids a cycle with the CV worker used by upload dispatch.
    from app.services.cv_files import check_upload_scope, get_file

    if lock:
        session.scalar(
            select(CvFile)
            .where(CvFile.id == file_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    session.execute(select(func.pg_advisory_xact_lock(0x4356, 10)))
    file = get_file(session, actor, file_id)
    if file.storage_key is None:
        raise AppError("NOT_FOUND", "Không tìm thấy tệp CV.", 404)
    check_upload_scope(session, actor, file.job_id)
    if actor.role == UserRole.recruiter and file.job_id is None and file.uploaded_by != actor.id:
        raise AppError("FORBIDDEN", "Bạn không có quyền duyệt tệp CV này.", 403)
    if file.review_candidate_id:
        eligible_candidate(session, file.review_candidate_id, lock=lock)
    _, emails, phones = redact_contacts(file.extracted_text or "")
    if erased_before(session, emails=emails, phones=phones, received_at=file.created_at):
        raise AppError("NOT_FOUND", "Không tìm thấy tệp CV.", 404)
    return file


def _match(session: Session, text: str | None) -> Candidate | None:
    if not text:
        return None
    _, emails, phones = redact_contacts(text)
    return match_candidate(session, emails=emails, phones=phones)


def _authorize_target(session: Session, actor: User, candidate: Candidate) -> None:
    try:
        authorize(actor, "job_candidates.view", candidate, session=session)
    except AppError:
        # A recruiter may also maintain their own private, unassigned uploads.
        own_file = session.scalar(
            select(CvFile.id)
            .where(
                CvFile.candidate_id == candidate.id,
                CvFile.uploaded_by == actor.id,
                CvFile.job_id.is_(None),
                CvFile.deleted_at.is_(None),
            )
            .limit(1)
        )
        if not actor.is_active or actor.role != UserRole.recruiter or own_file is None:
            raise


def detail(session: Session, actor: User, file_id: UUID) -> ReviewDetail:
    file = _read_file(session, actor, file_id)
    if file.status != ProcessingStatus.failed:
        raise AppError(
            "CV_REVIEW_CHANGED", "Trạng thái CV đã thay đổi. Hãy tải lại danh sách.", 409
        )
    checked = check_identity(session, actor, file, file.review_text or file.extracted_text)
    record_audit(
        session, actor_id=actor.id, action="cv_review.view", entity="cv_file", entity_id=file.id
    )
    job = session.get(Job, file.job_id) if file.job_id else None
    result = ReviewDetail(
        **_item(file, job.title if job else None).model_dump(),
        extracted_text=file.extracted_text,
        review_text=file.review_text,
        **checked.model_dump(),
    )
    session.commit()
    return result


def check_identity(session: Session, actor: User, file: CvFile, text: str | None) -> IdentityCheck:
    identity = None
    blocked = False
    try:
        candidate = _match(session, text)
        if candidate:
            _authorize_target(session, actor, candidate)
            eligible_candidate(session, candidate.id)
            identity = IdentityMatch(
                id=candidate.id,
                full_name=candidate.full_name,
                email=candidate.email,
                phone=candidate.phone,
            )
    except (AppError, IdentityConflict):
        blocked = True
    return IdentityCheck(identity_match=identity, identity_blocked=blocked)


def check_text(session: Session, actor: User, file_id: UUID, text: str | None) -> IdentityCheck:
    file = _read_file(session, actor, file_id)
    if file.status != ProcessingStatus.failed:
        raise AppError(
            "CV_REVIEW_CHANGED", "Trạng thái CV đã thay đổi. Hãy tải lại danh sách.", 409
        )
    return check_identity(
        session, actor, file, text if text is not None else file.review_text or file.extracted_text
    )


def retry(session: Session, actor: User, file_id: UUID, body: ReviewRetry) -> ReviewAccepted:
    file = _read_file(session, actor, file_id, lock=True)
    if file.status != ProcessingStatus.failed or file.review_revision != body.expected_revision:
        raise AppError(
            "CV_REVIEW_CHANGED", "CV đã được xử lý hoặc đang có người duyệt. Hãy tải lại.", 409
        )
    text = body.text if body.text is not None else file.review_text or file.extracted_text
    candidate = _match(session, text)
    if candidate is not None:
        _authorize_target(session, actor, candidate)
        eligible_candidate(session, candidate.id, lock=True)
        if not body.confirm_identity or body.candidate_id != candidate.id:
            raise AppError(
                "CV_CONFIRM_IDENTITY",
                "Hãy kiểm tra và xác nhận đúng ứng viên trước khi cập nhật.",
                409,
            )
    elif body.candidate_id is not None or body.confirm_identity:
        raise AppError(
            "CV_IDENTITY_CHANGED",
            "Liên hệ trong CV không khớp hồ sơ đã chọn. Hãy kiểm tra lại.",
            409,
        )
    if body.text is not None:
        file.review_text = body.text
    file.review_candidate_id = candidate.id if candidate else None
    file.reviewed_by = actor.id
    file.reviewed_at = datetime.now(UTC)
    file.review_revision += 1
    file.status = ProcessingStatus.pending
    file.error = None
    file.processing_code = None
    record_audit(
        session,
        actor_id=actor.id,
        action="cv_review.approved",
        entity="cv_file",
        entity_id=file.id,
        details={
            "revision": file.review_revision,
            "identity_confirmed": candidate is not None,
            "text_corrected": body.text is not None,
        },
    )
    session.commit()
    from app.workers.tasks import process_cv_file

    try:
        process_cv_file.delay(str(file.id))
    except Exception:
        session.rollback()
        # Recheck after enqueue failure: a concurrent worker may already have finished.
        session.refresh(file, with_for_update=True)
        if file.status == ProcessingStatus.pending:
            file.status = ProcessingStatus.failed
            file.processing_code = "CV_QUEUE_UNAVAILABLE"
            file.error = "Không thể xếp hàng xử lý. Vui lòng gửi xử lý lại."
            session.commit()
        logger.warning("CV review dispatch failed", extra={"cv_file_id": str(file.id)})
    session.refresh(file)
    return ReviewAccepted(id=file.id, status=file.status, review_revision=file.review_revision)


def review_target(session: Session, file: CvFile) -> UUID | None:
    """Recheck the human authority immediately before the worker persists identity."""
    if file.reviewed_by is None:
        return None
    actor = session.scalar(
        select(User).where(User.id == file.reviewed_by).execution_options(populate_existing=True)
    )
    if actor is None or not actor.is_active:
        raise AppError(
            "CV_REVIEW_FORBIDDEN", "Quyền duyệt CV đã thay đổi. Cần HR kiểm tra lại.", 403
        )
    _read_file(session, actor, file.id)
    if file.review_candidate_id:
        target = eligible_candidate(session, file.review_candidate_id, lock=True)
        _authorize_target(session, actor, target)
    return file.review_candidate_id
