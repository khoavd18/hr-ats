import re
from datetime import date, datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.schemas.users import InputModel

PublishChannel = Literal["webhook", "linkedin", "facebook"]
PUBLISH_CHANNEL_ORDER: tuple[PublishChannel, ...] = ("webhook", "linkedin", "facebook")
PublicationStatus = Literal["not_published", "pending", "published", "unpublished", "failed"]
PublicationAction = Literal["publish", "unpublish"]
ReceiptStatus = Literal["published", "unpublished", "failed"]
Revision = Annotated[int, Field(strict=True, ge=1, le=2147483647)]


_PUBLIC_DOMAIN_RE = re.compile(
    r"^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+"
    r"(?:[a-z]{2,63}|xn--[a-z0-9](?:[a-z0-9-]{0,57}[a-z0-9])?)$",
    re.ASCII,
)


def _validate_https_public_url(value: str | None) -> str | None:
    if value is None:
        return None
    if (
        not value
        or len(value) > 500
        or not value.isascii()
        or "\\" in value
        or any(ord(ch) <= 32 or ord(ch) == 127 for ch in value)
    ):
        raise ValueError("URL phải là liên kết HTTPS hợp lệ.")
    parts = urlsplit(value)
    try:
        port = parts.port
    except ValueError:
        raise ValueError("URL phải là liên kết HTTPS hợp lệ.") from None
    host = (parts.hostname or "").rstrip(".").lower()
    if (
        parts.scheme != "https"
        or port == 0
        or parts.username is not None
        or parts.password is not None
        or not host
        or len(host) > 253
        or host == "localhost"
        or host.endswith((".localhost", ".local", ".internal"))
        or _PUBLIC_DOMAIN_RE.fullmatch(host) is None
    ):
        raise ValueError("URL phải là liên kết HTTPS công khai.")
    return value


def _validate_external_id(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 200 or any(ord(ch) < 32 or ord(ch) == 127 for ch in cleaned):
        raise ValueError("Mã tin ngoài không hợp lệ.")
    return cleaned


class PublicationRead(BaseModel):
    channel: PublishChannel
    status: PublicationStatus
    action: PublicationAction
    revision: int
    synced_revision: int
    external_id: str | None
    external_url: str | None
    last_error_code: str | None
    requested_at: datetime | None
    synced_at: datetime | None


class PublicationList(BaseModel):
    enabled: bool
    items: list[PublicationRead]


class PublicationSnapshot(BaseModel):
    job_id: UUID
    channel: PublishChannel
    revision: Revision
    action: PublicationAction
    title: str
    description: str
    must_have: list[str]
    nice_to_have: list[str]
    location: str | None
    employment_type: str | None
    headcount: int
    deadline: date | None
    external_id: str | None


class PublicationReceipt(InputModel):
    delivery_id: UUID
    revision: Revision
    status: ReceiptStatus
    external_id: str | None = None
    external_url: str | None = None
    error_code: Annotated[str | None, Field(pattern=r"^[A-Z0-9_]{1,64}$")] = None

    @field_validator("external_id")
    @classmethod
    def check_external_id(cls, value: str | None) -> str | None:
        return _validate_external_id(value)

    @field_validator("external_url")
    @classmethod
    def check_external_url(cls, value: str | None) -> str | None:
        return _validate_https_public_url(value)
