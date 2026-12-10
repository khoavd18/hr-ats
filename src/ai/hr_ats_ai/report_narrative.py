"""Model-selected, grounded aggregate commentary; never receives candidate data.

The model orders a bounded vocabulary of neutral factual sentences. This is a
deterministic grounding contract, not a claim about open-ended model accuracy.
Human edits use a separate rule-based safety check, not full named-entity recognition.
"""

import re
import unicodedata
from dataclasses import dataclass, field
from html import unescape
from typing import Annotated

from pydantic import Field, ValidationError, field_validator

from hr_ats_ai.llm import LLMClient, LLMValidationError, get_llm_client
from hr_ats_ai.prompts import load_prompt
from hr_ats_ai.redact import redact_contacts
from hr_ats_ai.schemas import AIOutput

SNAPSHOT_KEYS = (
    "new_cvs",
    "screened",
    "submitted",
    "interviews",
    "offers",
    "placements",
    "overdue_jobs",
)
MAX_COUNT = 2**31 - 1
MAX_TEXT_LENGTH = 2000
REPORT_SENTENCES = {
    "new_cvs": "Báo cáo ghi nhận CV mới trong kỳ.",
    "screened": "Báo cáo ghi nhận hoạt động sàng lọc CV trong kỳ.",
    "submitted": "Báo cáo ghi nhận hồ sơ được gửi tới đơn vị tuyển trong kỳ.",
    "interviews": "Báo cáo ghi nhận hoạt động phỏng vấn trong kỳ.",
    "offers": "Báo cáo ghi nhận hoạt động offer trong kỳ.",
    "placements": "Báo cáo ghi nhận placement trong kỳ.",
    "overdue_jobs": "Báo cáo ghi nhận Job quá hạn cần HR xem xét.",
}
EMPTY_REPORT_TEXT = (
    "Chưa ghi nhận CV mới, hoạt động tuyển dụng hoặc Job quá hạn trong dữ liệu báo cáo."
)
_ALLOWED_SENTENCES = frozenset((*REPORT_SENTENCES.values(), EMPTY_REPORT_TEXT))
_URL = re.compile(
    r"\b[a-z][a-z0-9+.-]*\s*:\s*(?://|\\\\)"
    r"|\b(?:https?|ftp|file|smb|mailto|tel|data|javascript)\s*:"
    r"|\bwww\s*\.|(?<!\w)(?:[\w-]+\.)+[a-z]{2,63}(?!\w)",
    re.I,
)
_MARKUP = re.compile(
    r"[<>`*]|__|~~|(?:^|\s)_[^_\n]+_(?=\W|$)|!\s*\[|\[[^\]]*\]\s*\("
    r"|(?:^|\n)\s*(?:#{1,6}\s|[-+]\s|\|)"
)
_IDENTITY = re.compile(
    r"\b(?:ho(?: va)? ten|full name|candidate name|recruiter name|ten ung vien|ten nhan vien|"
    r"ngay sinh|nam sinh|sinh ngay|sinh nam|date of birth|birth date|dob|year of birth|"
    r"gioi tinh|gender|marital status|tinh trang hon nhan|dia chi|address|noi o|noi cu tru|"
    r"ho khau|cccd|cmnd|can cuoc|ho chieu|passport|national id|identity (?:card|number)|"
    r"ssn|social security|so tai khoan|bank account|iban|benh an|tinh trang suc khoe|"
    r"medical (?:condition|history|record)|diagnosed with|tien su benh|"
    r"email|e-mail|dien thoai|phone|mobile)\b"
    r"|\b(?:ten|name|age|tuoi|sex|suc khoe|health status)\s*[:=：]"
    r"|\b\d{1,3}\s*(?:tuoi|years? old)\b"
    r"|\b[a-z]{1,2}\d{7,9}\b|(?<!\w)(?:\d[ \t.-]*){9,19}(?!\w)",
    re.I,
)


def _fold(text: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
        if not unicodedata.combining(char)
    )


def _sentences(text: str) -> tuple[str, ...]:
    if not text.endswith("."):
        raise ValueError("Nhận xét báo cáo không hợp lệ.")
    sentences = tuple(part.strip() + "." for part in text[:-1].split("."))
    if len(set(sentences)) != len(sentences) or not set(sentences) <= _ALLOWED_SENTENCES:
        raise ValueError("Nhận xét báo cáo không hợp lệ.")
    return sentences


def validate_report_text(text: str, *, human: bool = False) -> str:
    """Validate plain commentary using known contact/identity patterns, not full NER.

    AI text is limited to approved neutral sentences with no Unicode numerals.
    HR may freely edit prose and ordinary counts; known personal-data markers,
    contact details, links, markup and hidden control characters remain forbidden.
    Exceptions deliberately contain neither the rejected text nor matched data.
    """
    if type(text) is not str or not text.strip() or len(text) > MAX_TEXT_LENGTH:
        raise ValueError("Nhận xét báo cáo không hợp lệ.")
    text = unicodedata.normalize("NFC", text).strip()
    inspection = unicodedata.normalize("NFKC", text)
    _, emails, phones = redact_contacts(inspection)
    if (
        emails
        or phones
        or "@" in inspection
        or _URL.search(inspection)
        or _MARKUP.search(inspection)
        or unescape(inspection) != inspection
        or _IDENTITY.search(_fold(inspection))
        or any(unicodedata.category(char).startswith("C") and char not in "\n\t" for char in text)
        or (not human and any(char.isnumeric() for char in inspection))
    ):
        raise ValueError("Nhận xét báo cáo không hợp lệ.")
    if not human:
        text = " ".join(text.split())
        _sentences(text)
    return text


class ReportNarrativeOutput(AIOutput):
    """Report-only structured output; no counts, identifiers or extra fields."""

    text: Annotated[str, Field(min_length=1, max_length=MAX_TEXT_LENGTH)]

    @field_validator("text")
    @classmethod
    def safe_grounding_vocabulary(cls, value: str) -> str:
        return validate_report_text(value)


@dataclass(frozen=True)
class ReportNarrativeResult:
    text: str = field(repr=False)
    model: str
    prompt_version: str


def _validate_snapshot(snapshot: dict[str, int]) -> dict[str, int]:
    if (
        type(snapshot) is not dict
        or set(snapshot) != set(SNAPSHOT_KEYS)
        or any(type(value) is not int or not 0 <= value <= MAX_COUNT for value in snapshot.values())
    ):
        raise ValueError("Số liệu báo cáo không hợp lệ.")
    return {key: snapshot[key] for key in SNAPSHOT_KEYS}


def _expected_sentences(snapshot: dict[str, int]) -> tuple[str, ...]:
    return tuple(REPORT_SENTENCES[key] for key in SNAPSHOT_KEYS if snapshot[key] > 0) or (
        EMPTY_REPORT_TEXT,
    )


def generate_report_narrative(
    snapshot: dict[str, int], *, client: LLMClient | None = None
) -> ReportNarrativeResult:
    """Send only exact aggregate fields, then require complete grounded commentary."""
    snapshot = _validate_snapshot(snapshot)
    client = client if client is not None else get_llm_client()
    prompt = load_prompt("report_narrative", 1).render(snapshot=snapshot)
    output = client.complete_json(
        system=prompt.system, user=prompt.user, schema=ReportNarrativeOutput, temperature=0
    )
    try:
        if not isinstance(output, ReportNarrativeOutput):
            raise ValueError
        # Revalidate even custom adapters/model_construct so the boundary stays strict.
        output = ReportNarrativeOutput.model_validate(output.model_dump(), strict=True)
        if set(_sentences(output.text)) != set(_expected_sentences(snapshot)):
            raise ValueError
    except (ValidationError, ValueError, TypeError):
        raise LLMValidationError() from None
    return ReportNarrativeResult(output.text, client.model, prompt.prompt_version)
