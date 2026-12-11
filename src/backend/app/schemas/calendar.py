from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import Field, StringConstraints

from app.schemas.users import InputModel

Revision = Annotated[int, Field(strict=True, ge=1, le=2147483647)]
CalendarState = Literal["disabled", "not_synced", "pending", "synced", "failed"]
MeetingURL = Annotated[
    str,
    StringConstraints(
        pattern=r"^https://meet\.google\.com/[a-z]{3}-[a-z]{4}-[a-z]{3}$", max_length=200
    ),
]


class CalendarSnapshot(InputModel):
    interview_id: UUID
    application_id: UUID
    revision: Revision
    cancelled: bool
    round: int
    start: datetime
    end: datetime
    google_event_id: str
    application_path: str


class CalendarReceipt(InputModel):
    delivery_id: UUID
    revision: Revision
    google_event_id: Annotated[str, Field(pattern=r"^ats[a-f0-9]{32}$")]
    cancelled: bool = False
    meeting_url: MeetingURL | None = None


class CalendarStatus(InputModel):
    status: CalendarState
    meeting_url: str | None
    revision: int
