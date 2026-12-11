from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response

from app.api.cv_files import client_ip
from app.api.dependencies import DB, CurrentUser
from app.schemas.zalo import (
    ZaloDraftCreate,
    ZaloMessageList,
    ZaloMessageRead,
    ZaloTemplateCreate,
    ZaloTemplateList,
    ZaloTemplatePatch,
    ZaloTemplateRead,
)
from app.services import zalo


def _no_store(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(tags=["zalo"], dependencies=[Depends(_no_store)])


@router.get("/zalo/templates", response_model=ZaloTemplateList)
def list_templates(session: DB, actor: CurrentUser) -> ZaloTemplateList:
    return zalo.list_templates(session, actor)


@router.post("/zalo/templates", response_model=ZaloTemplateRead, status_code=201)
def create_template(
    body: ZaloTemplateCreate, request: Request, session: DB, actor: CurrentUser
) -> ZaloTemplateRead:
    return zalo.create_template(session, actor, body, ip=client_ip(request))


@router.patch("/zalo/templates/{template_id}", response_model=ZaloTemplateRead)
def update_template(
    template_id: UUID,
    body: ZaloTemplatePatch,
    request: Request,
    session: DB,
    actor: CurrentUser,
) -> ZaloTemplateRead:
    return zalo.update_template(session, actor, template_id, body, ip=client_ip(request))


@router.get("/applications/{application_id}/zalo-messages", response_model=ZaloMessageList)
def list_messages(application_id: UUID, session: DB, actor: CurrentUser) -> ZaloMessageList:
    return zalo.list_messages(session, actor, application_id)


@router.post(
    "/applications/{application_id}/zalo-messages",
    response_model=ZaloMessageRead,
    status_code=201,
)
def create_draft(
    application_id: UUID,
    body: ZaloDraftCreate,
    request: Request,
    session: DB,
    actor: CurrentUser,
) -> ZaloMessageRead:
    return zalo.create_draft(session, actor, application_id, body, ip=client_ip(request))


@router.post("/zalo/messages/{message_id}/send", response_model=ZaloMessageRead, status_code=202)
def confirm_send(
    message_id: UUID, request: Request, session: DB, actor: CurrentUser
) -> ZaloMessageRead:
    return zalo.confirm_send(session, actor, message_id, ip=client_ip(request))


@router.post("/zalo/messages/{message_id}/cancel", response_model=ZaloMessageRead)
def cancel_message(
    message_id: UUID, request: Request, session: DB, actor: CurrentUser
) -> ZaloMessageRead:
    return zalo.cancel_message(session, actor, message_id, ip=client_ip(request))
