import re
from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.schemas.users import InputModel

ZaloPurpose = Literal[
    "cv_received",
    "interview_invite",
    "interview_reminder",
    "offer_notice",
    "rejection_notice",
]
ZaloStatus = Literal["draft", "queued", "sending", "sent", "failed", "cancelled"]
_TEMPLATE_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$", re.ASCII)
_PARAM_KEY_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$", re.ASCII)


def _clean_text(value: str, *, max_length: int) -> str:
    cleaned = value.strip()
    if (
        not cleaned
        or len(cleaned) > max_length
        or any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned)
    ):
        raise ValueError("Giá trị văn bản không hợp lệ.")
    return cleaned


def _clean_param_keys(keys: list[str]) -> list[str]:
    if len(keys) > 20:
        raise ValueError("Tối đa 20 tham số cho mỗi mẫu Zalo ZNS.")
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in keys:
        if not isinstance(raw, str) or not _PARAM_KEY_RE.fullmatch(raw):
            raise ValueError("Tên tham số mẫu Zalo ZNS không hợp lệ.")
        if raw in seen:
            raise ValueError("Tên tham số mẫu Zalo ZNS bị trùng.")
        seen.add(raw)
        cleaned.append(raw)
    return cleaned


class ZaloTemplateCreate(InputModel):
    template_id: Annotated[str, Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")]
    name: str
    purpose: ZaloPurpose
    param_keys: list[str] = Field(default_factory=list)

    @field_validator("template_id")
    @classmethod
    def check_template_id(cls, value: str) -> str:
        if not _TEMPLATE_ID_RE.fullmatch(value):
            raise ValueError("Mã mẫu Zalo ZNS không hợp lệ.")
        return value

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str) -> str:
        return _clean_text(value, max_length=200)

    @field_validator("param_keys")
    @classmethod
    def check_param_keys(cls, value: list[str]) -> list[str]:
        return _clean_param_keys(value)


class ZaloTemplatePatch(InputModel):
    name: str | None = None
    purpose: ZaloPurpose | None = None
    param_keys: list[str] | None = None
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def check_name(cls, value: str | None) -> str | None:
        return None if value is None else _clean_text(value, max_length=200)

    @field_validator("param_keys")
    @classmethod
    def check_param_keys(cls, value: list[str] | None) -> list[str] | None:
        return None if value is None else _clean_param_keys(value)


class ZaloTemplateRead(BaseModel):
    id: UUID
    template_id: str
    name: str
    purpose: ZaloPurpose
    param_keys: list[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ZaloTemplateList(BaseModel):
    items: list[ZaloTemplateRead]


class ZaloDraftCreate(InputModel):
    template_id: UUID
    to_phone: str | None = Field(default=None, max_length=32)
    template_data: dict[str, str] = Field(default_factory=dict)


class ZaloMessageRead(BaseModel):
    id: UUID
    application_id: UUID | None
    template_id: UUID | None
    template_code: str | None
    template_name: str | None
    to_phone: str | None
    template_data: dict[str, str] | None
    status: ZaloStatus
    external_message_id: str | None
    error_code: str | None
    confirmed_by: UUID | None
    confirmed_at: datetime | None
    sent_at: datetime | None
    created_at: datetime


class ZaloMessageList(BaseModel):
    enabled: bool
    items: list[ZaloMessageRead]
