"""Zalo ZNS template registry and human-confirmed candidate draft/send workflow (T51)."""

import logging
from datetime import UTC, datetime
from typing import cast
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.permissions import authorize
from app.models import Application, User, ZaloMessage, ZaloTemplate
from app.schemas.zalo import (
    ZaloDraftCreate,
    ZaloMessageList,
    ZaloMessageRead,
    ZaloPurpose,
    ZaloStatus,
    ZaloTemplateCreate,
    ZaloTemplateList,
    ZaloTemplatePatch,
    ZaloTemplateRead,
)
from app.services.applications import application_for_update, eligible_candidate
from app.services.audit import record_audit
from app.services.profile import accessible_application
from app.zalo.client import normalize_vn_phone

logger = logging.getLogger(__name__)
MAX_PARAM_VALUE_LENGTH = 200


def _serialize_template(row: ZaloTemplate) -> ZaloTemplateRead:
    return ZaloTemplateRead(
        id=row.id,
        template_id=row.template_id,
        name=row.name,
        purpose=cast(ZaloPurpose, row.purpose),
        param_keys=list(row.param_keys or []),
        is_active=row.is_active,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _serialize_message(row: ZaloMessage, template: ZaloTemplate | None) -> ZaloMessageRead:
    return ZaloMessageRead(
        id=row.id,
        application_id=row.application_id,
        template_id=row.template_id,
        template_code=template.template_id if template else None,
        template_name=template.name if template else None,
        to_phone=row.to_phone,
        template_data=dict(row.template_data) if row.template_data is not None else None,
        status=cast(ZaloStatus, row.status),
        external_message_id=row.external_message_id,
        error_code=row.error_code,
        confirmed_by=row.confirmed_by,
        confirmed_at=row.confirmed_at,
        sent_at=row.sent_at,
        created_at=row.created_at,
    )


def validate_template_data(
    raw_data: dict[str, str] | None, allowed_keys: list[str]
) -> dict[str, str]:
    if not isinstance(raw_data, dict):
        raise AppError("VALIDATION_ERROR", "Tham số mẫu Zalo ZNS không hợp lệ.", 422)
    if set(raw_data.keys()) != set(allowed_keys):
        raise AppError(
            "VALIDATION_ERROR",
            "Danh sách tham số không khớp với mẫu Zalo ZNS đã đăng ký.",
            422,
        )
    cleaned: dict[str, str] = {}
    for key in allowed_keys:
        val = raw_data.get(key)
        if not isinstance(val, str):
            raise AppError("VALIDATION_ERROR", "Giá trị tham số mẫu Zalo ZNS không hợp lệ.", 422)
        trimmed = val.strip()
        if (
            not trimmed
            or len(trimmed) > MAX_PARAM_VALUE_LENGTH
            or any(ord(ch) < 32 or ord(ch) == 127 for ch in trimmed)
        ):
            raise AppError(
                "VALIDATION_ERROR",
                "Mỗi tham số mẫu Zalo ZNS cần dài 1 đến 200 ký tự và không chứa ký tự điều khiển.",
                422,
            )
        cleaned[key] = trimmed
    return cleaned


def _require_application(
    session: Session, actor: User, application_id: UUID, action: str
) -> Application:
    application = accessible_application(session, actor, application_id)
    authorize(actor, action, application, session=session)
    return application


def list_templates(session: Session, actor: User) -> ZaloTemplateList:
    if not actor.is_active:
        raise AppError("FORBIDDEN", "Bạn không có quyền thực hiện thao tác này.", 403)
    rows = session.scalars(
        select(ZaloTemplate).order_by(ZaloTemplate.is_active.desc(), ZaloTemplate.name.asc())
    )
    return ZaloTemplateList(items=[_serialize_template(row) for row in rows])


def create_template(
    session: Session, actor: User, body: ZaloTemplateCreate, *, ip: str | None = None
) -> ZaloTemplateRead:
    authorize(actor, "email_templates.manage")
    row = ZaloTemplate(
        template_id=body.template_id,
        name=body.name,
        purpose=body.purpose,
        param_keys=list(body.param_keys),
        is_active=True,
    )
    session.add(row)
    try:
        session.flush()
    except IntegrityError:
        session.rollback()
        raise AppError("ZALO_TEMPLATE_EXISTS", "Mã mẫu Zalo ZNS này đã tồn tại.", 409) from None
    record_audit(
        session,
        actor_id=actor.id,
        action="zalo.template_created",
        entity="zalo_template",
        entity_id=row.id,
        ip=ip,
        details={"template_code": row.template_id, "purpose": row.purpose},
    )
    session.commit()
    session.refresh(row)
    return _serialize_template(row)


def update_template(
    session: Session,
    actor: User,
    template_row_id: UUID,
    body: ZaloTemplatePatch,
    *,
    ip: str | None = None,
) -> ZaloTemplateRead:
    authorize(actor, "email_templates.manage")
    row = session.get(ZaloTemplate, template_row_id, with_for_update=True)
    if row is None:
        raise AppError("NOT_FOUND", "Không tìm thấy mẫu Zalo ZNS.", 404)
    changed: list[str] = []
    if body.name is not None and body.name != row.name:
        row.name = body.name
        changed.append("name")
    if body.purpose is not None and body.purpose != row.purpose:
        row.purpose = body.purpose
        changed.append("purpose")
    if body.param_keys is not None and body.param_keys != row.param_keys:
        row.param_keys = list(body.param_keys)
        changed.append("param_keys")
    if body.is_active is not None and body.is_active != row.is_active:
        row.is_active = body.is_active
        changed.append("is_active")
    row.updated_at = datetime.now(UTC)
    record_audit(
        session,
        actor_id=actor.id,
        action="zalo.template_updated",
        entity="zalo_template",
        entity_id=row.id,
        ip=ip,
        details={"fields": changed},
    )
    session.commit()
    session.refresh(row)
    return _serialize_template(row)


def list_messages(session: Session, actor: User, application_id: UUID) -> ZaloMessageList:
    _require_application(session, actor, application_id, "job_candidates.view")
    rows = session.execute(
        select(ZaloMessage, ZaloTemplate)
        .outerjoin(ZaloTemplate, ZaloMessage.template_id == ZaloTemplate.id)
        .where(ZaloMessage.application_id == application_id, ZaloMessage.deleted_at.is_(None))
        .order_by(ZaloMessage.created_at.desc(), ZaloMessage.id.desc())
    ).all()
    return ZaloMessageList(
        enabled=get_settings().zalo_zns_enabled,
        items=[_serialize_message(msg, tpl) for msg, tpl in rows],
    )


def _locked_message_in_order(
    session: Session, actor: User, message_id: UUID, *, lock_candidate: bool = True
) -> tuple[ZaloMessage, Application]:
    """Lock Application -> Candidate -> ZaloMessage consistently to avoid deadlock with freeze."""
    application_id = session.scalar(
        select(ZaloMessage.application_id).where(
            ZaloMessage.id == message_id, ZaloMessage.deleted_at.is_(None)
        )
    )
    if application_id is None:
        raise AppError("NOT_FOUND", "Không tìm thấy tin nhắn Zalo.", 404)
    application = application_for_update(session, application_id)
    if application is None or application.deleted_at is not None:
        raise AppError("NOT_FOUND", "Không tìm thấy tin nhắn Zalo.", 404)
    authorize(actor, "emails.send", application, session=session)
    if lock_candidate:
        eligible_candidate(session, application.candidate_id, lock=True)
    row = session.scalar(
        select(ZaloMessage)
        .where(
            ZaloMessage.id == message_id,
            ZaloMessage.application_id == application.id,
            ZaloMessage.deleted_at.is_(None),
        )
        .with_for_update()
        .execution_options(populate_existing=True)
    )
    if row is None:
        raise AppError("NOT_FOUND", "Không tìm thấy tin nhắn Zalo.", 404)
    return row, application


def _consented_phone(candidate_phone: str | None, requested_phone: str | None) -> str:
    stored = normalize_vn_phone(candidate_phone)
    if stored is None:
        raise AppError("INVALID_PHONE", "Số điện thoại Việt Nam của ứng viên không hợp lệ.", 422)
    if requested_phone is not None:
        requested = normalize_vn_phone(requested_phone)
        if requested is None:
            raise AppError(
                "INVALID_PHONE", "Số điện thoại Việt Nam của ứng viên không hợp lệ.", 422
            )
        if requested != stored:
            raise AppError(
                "PHONE_MISMATCH",
                "Số điện thoại gửi Zalo phải khớp với số điện thoại đã lưu trên hồ sơ ứng viên.",
                422,
            )
    return stored


def create_draft(
    session: Session,
    actor: User,
    application_id: UUID,
    body: ZaloDraftCreate,
    *,
    ip: str | None = None,
) -> ZaloMessageRead:
    """Always saves a draft only. Sending requires an explicit HR confirmation step."""
    application = _require_application(session, actor, application_id, "emails.send")
    candidate = eligible_candidate(session, application.candidate_id)
    if candidate.consent_at is None:
        raise AppError(
            "CONSENT_REQUIRED",
            "Ứng viên chưa có bằng chứng đồng ý xử lý dữ liệu cá nhân nên chưa thể tạo tin Zalo.",
            422,
        )
    normalized_phone = _consented_phone(candidate.phone, body.to_phone)
    template = session.get(ZaloTemplate, body.template_id)
    if template is None:
        raise AppError("NOT_FOUND", "Không tìm thấy mẫu Zalo ZNS.", 404)
    if not template.is_active:
        raise AppError("ZALO_TEMPLATE_INACTIVE", "Mẫu Zalo ZNS này đang ngừng sử dụng.", 409)
    cleaned_data = validate_template_data(body.template_data, list(template.param_keys or []))
    row = ZaloMessage(
        application_id=application.id,
        template_id=template.id,
        to_phone=normalized_phone,
        template_data=cleaned_data,
        status="draft",
        created_by=actor.id,
    )
    session.add(row)
    session.flush()
    record_audit(
        session,
        actor_id=actor.id,
        action="zalo.message_drafted",
        entity="zalo_message",
        entity_id=row.id,
        ip=ip,
        details={"application_id": str(application.id), "template_id": str(template.id)},
    )
    session.commit()
    session.refresh(row)
    return _serialize_message(row, template)


def confirm_send(
    session: Session, actor: User, message_id: UUID, *, ip: str | None = None
) -> ZaloMessageRead:
    """Queue a previously previewed Zalo ZNS draft only after explicit HR confirmation."""
    from app.workers.zalo import send_zalo_message

    row, application = _locked_message_in_order(session, actor, message_id, lock_candidate=True)
    if not get_settings().zalo_zns_enabled:
        raise AppError("INTEGRATION_DISABLED", "Chưa bật tính năng gửi tin Zalo ZNS.", 409)
    candidate = eligible_candidate(session, application.candidate_id)
    if candidate.consent_at is None:
        raise AppError(
            "CONSENT_REQUIRED",
            "Ứng viên chưa có bằng chứng đồng ý xử lý dữ liệu cá nhân nên không thể gửi tin Zalo.",
            422,
        )
    if row.status not in {"draft", "failed"}:
        raise AppError("ZALO_INVALID_STATUS", "Chỉ có thể gửi tin nháp hoặc tin gửi lỗi.", 409)
    _consented_phone(candidate.phone, row.to_phone)
    template = session.get(ZaloTemplate, row.template_id) if row.template_id else None
    if template is None or not template.is_active:
        raise AppError("ZALO_TEMPLATE_INACTIVE", "Mẫu Zalo ZNS này đang ngừng sử dụng.", 409)
    validate_template_data(row.template_data, list(template.param_keys or []))
    now = datetime.now(UTC)
    tracking_id = uuid4().hex
    row.status = "queued"
    row.confirmed_by = actor.id
    row.confirmed_at = now
    row.tracking_id = tracking_id
    row.scheduled_for = now
    row.error_code = None
    row.updated_at = now
    record_audit(
        session,
        actor_id=actor.id,
        action="zalo.message_confirmed",
        entity="zalo_message",
        entity_id=row.id,
        ip=ip,
        details={"application_id": str(application.id), "template_id": str(template.id)},
    )
    scheduled_iso = now.isoformat()
    row_id_str = str(row.id)
    result = _serialize_message(row, template)
    session.commit()
    try:
        send_zalo_message.apply_async(args=(row_id_str, tracking_id, scheduled_iso), queue="email")
    except Exception:
        logger.error("Zalo ZNS queue dispatch failed", extra={"zalo_message_id": row_id_str})
        failed = session.get(ZaloMessage, message_id, with_for_update=True)
        if failed is not None and failed.status == "queued" and failed.tracking_id == tracking_id:
            failed.status = "failed"
            failed.error_code = "ZALO_QUEUE_UNAVAILABLE"
            failed.updated_at = datetime.now(UTC)
            session.commit()
        raise AppError(
            "SERVICE_UNAVAILABLE",
            "Không thể xếp hàng gửi tin Zalo. Vui lòng thử lại.",
            503,
        ) from None
    return result


def cancel_message(
    session: Session, actor: User, message_id: UUID, *, ip: str | None = None
) -> ZaloMessageRead:
    row, _application = _locked_message_in_order(session, actor, message_id, lock_candidate=True)
    if row.status not in {"draft", "queued"}:
        raise AppError("ZALO_INVALID_STATUS", "Chỉ có thể huỷ tin nháp hoặc đang chờ gửi.", 409)
    row.status = "cancelled"
    row.scheduled_for = None
    row.updated_at = datetime.now(UTC)
    template = session.get(ZaloTemplate, row.template_id) if row.template_id else None
    record_audit(
        session,
        actor_id=actor.id,
        action="zalo.message_cancelled",
        entity="zalo_message",
        entity_id=row.id,
        ip=ip,
        details={"application_id": str(row.application_id)},
    )
    result = _serialize_message(row, template)
    session.commit()
    return result
