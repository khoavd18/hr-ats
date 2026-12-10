"""Local, deterministic CV redaction. Never logs text or inferred identities."""

import re
import unicodedata

from hr_ats_ai.redact import redact_contacts


def _fold(value: str) -> str:
    return "".join(
        char
        for char in unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
        if not unicodedata.combining(char)
    )


def _mask_name(text: str, name: str) -> str:
    # Map folded offsets back to NFC text so accents/case of professional text
    # remain intact, even when casefold expands a character (e.g. sharp s).
    folded, offsets = "", []
    for index, char in enumerate(text):
        piece = _fold(char)
        folded += piece
        offsets.extend([index] * len(piece))
    words = _fold(name).split()
    if not words:
        return text
    pattern = r"(?<!\w)" + r"\s+".join(re.escape(word) for word in words) + r"(?!\w)"
    for match in reversed(list(re.finditer(pattern, folded))):
        text = text[: offsets[match.start()]] + "[TÊN]" + text[offsets[match.end() - 1] + 1 :]
    return text


_ICON = r"[\U0001F100-\U0001FAFF\u2600-\u27BF\u25AA-\u25CF\u2022\u2023\u25E6\u2043\uFE0E\uFE0F]"
_LEAD = rf"(?:{_ICON}\s*)*"
_NAME_LABEL = re.compile(rf"^\s*{_LEAD}(?:ho(?: va)? ten|full name|name)\s*[:：]\s*", re.I)
_PRIVATE_LABEL = re.compile(
    rf"(?:^|[|;•])\s*{_LEAD}(?:ngay sinh|nam sinh|sinh ngay|sinh nam|tuoi|gioi tinh|"
    r"tinh trang hon nhan|tinh trang gia dinh|hon nhan|"
    r"quoc tich|nationality|que quan|nguyen quan|hometown|noi sinh|place of birth|"
    r"dan toc|ethnicity|ton giao|religion|"
    r"chieu cao|height|can nang|weight|"
    r"nguoi tham chieu|tham chieu|references?|"
    r"facebook|zalo|linkedin|github|portfolio|website|"
    r"dia chi(?: nha| thuong tru| tam tru| hien tai)?|dia diem|location|city|"
    r"noi o|noi cu tru|ho khau|date of birth|birth date|dob|year of birth|age|"
    r"gender|sex|marital status|home address|address|residence)\b"
    r"(?:\s*[:：=\-]|\s+(?=\d)|\s*$)",
    re.I,
)
_GENDER_LINE = re.compile(rf"^\s*{_LEAD}(?:nam|nu|male|female|man|woman)\s*[.!]?\s*$")
_ICON_PRIVATE_LINE = re.compile(r"^\s*(?:🎂|🏠|🏡|📍|⚤|♂|♀|⚧)\s*\S")
_GENDER_PHRASE = re.compile(
    r"\b(?:toi la|ung vien|i am|candidate)\s+(?:nam|nu|male|female)\b"
    r"|\b\d{1,3}\s*(?:tuoi|years? old)\b"
)
_SOCIAL_URL = re.compile(
    r"(?i)(?:https?://)?(?:www\.)?"
    r"(?:facebook\.com|fb\.com|fb\.me|linkedin\.com|instagram\.com|"
    r"tiktok\.com|twitter\.com|x\.com|zalo\.me|github\.com|gitlab\.com)"
    r"(?:/[^\s<>]*)?(?![\w.])"
)
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>", re.I)
_PROFESSIONAL_SECTION = re.compile(
    rf"^\s*{_LEAD}(?:ky nang|skills?|kinh nghiem(?: lam viec)?|work experience|experience|"
    r"hoc van|education|ngon ngu|languages?|du an|projects?|chung chi|certifications?|"
    r"chuc danh|vi tri hien tai|current title|so nam kinh nghiem|years of experience|"
    r"muc tieu(?: nghe nghiep)?|career objective|objective|"
    r"professional summary|summary|profile|tom tat|gioi thieu(?: ban than)?|about me|"
    r"hoat dong|activities|giai thuong|awards|so thich|hobbies|interests)"
    r"(?:\s*[:：]|\s*$)",
    re.I,
)
_HEADER_PREFIX = re.compile(
    rf"^\s*{_LEAD}(?:cv|curriculum vitae|resume|ho so ung tuyen|ho so ca nhan|so yeu ly lich|"
    r"topcv|vietnamworks|itviec|careerviet|careerbuilder|glints|linkedin)\s*[:：\-–—|]\s*",
    re.I,
)

# Reject these documents instead of guessing how many following lines are private.
# Match personal-field labels and self-disclosures, not professional terms such as
# "healthcare software", "medical device engineering" or "tax accounting".
_RESTRICTED = re.compile(
    rf"(?:^|[\n|;•])\s*{_LEAD}(?:cccd|cmnd|can cuoc(?: cong dan)?|ho chieu|passport(?: number)?|"
    r"identity (?:card|number)|national id|ssn|social security(?: number)?|"
    r"ma so thue(?: ca nhan)?|tax (?:id|code|identification)(?: number)?|"
    r"(?:so )?bao hiem xa hoi|(?:so )?bao hiem y te|"
    r"social insurance(?: number)?|health insurance(?: number)?|"
    r"so (?:tai khoan|tk)|bank account(?: number)?|account number|iban|"
    r"suc khoe|tinh trang suc khoe|benh an|health(?: status)?|medical (?:condition|record)s?)"
    r"\b(?:\s*[:：=\-]|\s*$)"
    rf"|(?:^|[\n|;•])\s*{_LEAD}(?:mst|(?:so )?bhxh|(?:so )?bhyt)\b(?:\s*[:：=\-]|\s+(?=\d)|\s*$)"
    r"|\b(?:toi|i)\s+(?:duoc chan doan|mac benh|bi benh|have been diagnosed|was diagnosed)\b"
    r"|\b(?:tien su benh|diagnosed with|medical history)\b"
    r"|\b[a-z]{1,2}\d{7,9}\b|\b(?:\d[ \t]*){12,19}\b",
    re.I,
)


class CVPrivacyError(ValueError):
    def __init__(self) -> None:
        super().__init__("CV cần được HR kiểm tra và ẩn danh trước khi xử lý AI.")


def require_safe_cv(text: str) -> None:
    """Fail closed on recognized forbidden data, including legacy scoring text."""
    if _RESTRICTED.search(_fold(text)):
        raise CVPrivacyError()


def local_identity(text: str) -> tuple[str | None, str | None]:
    """Read explicit VI/EN identity labels locally; never ask a provider to infer them."""
    values: dict[str, str] = {}
    lines = unicodedata.normalize("NFC", text).splitlines()
    for index, line in enumerate(lines):
        folded = _fold(line)
        field = "full_name" if _NAME_LABEL.match(folded) else None
        if re.match(
            rf"^\s*{_LEAD}(?:dia chi(?: nha| thuong tru| tam tru| hien tai)?|"
            r"dia diem|location|city|home address|address)\s*[:：]",
            folded,
        ):
            field = "location"
        if field is None:
            continue
        value = re.split(r"[:：]", line, maxsplit=1)[1].strip()
        if not value and index + 1 < len(lines):
            value = lines[index + 1].strip()
        value = re.split(r"[|;•]", value, maxsplit=1)[0].strip()
        if value:
            values.setdefault(field, value)
    return values.get("full_name"), values.get("location")


def prepare_cv_for_ai(text: str, full_name: str | None) -> str:
    text, _, _ = redact_contacts(text)
    require_safe_cv(text)
    text = anonymize(text, full_name)
    # A generic CV heading (or an old redaction of that heading) must not hide
    # the next unlabeled name from the header heuristic. Never infer an identity.
    for line in text.splitlines():
        header = line.strip()
        folded_header = _fold(header)
        if _PROFESSIONAL_SECTION.match(folded_header):
            break
        if _HEADER_PREFIX.match(folded_header):
            remainder = re.split(r"[:：\-–—|]", header, maxsplit=1)[1].strip()
            candidate_header = re.split(r"[\-–—|]", remainder, maxsplit=1)[0].strip()
            if re.fullmatch(
                r"[^\W\d_]+(?:[ \t]+[^\W\d_]+){1,5}", candidate_header
            ) and not _PROFESSIONAL_SECTION.match(_fold(candidate_header)):
                text = _mask_name(text, candidate_header)
            continue
        if re.fullmatch(r"[^\W\d_]+(?:[ \t]+[^\W\d_]+){1,5}", header):
            text = _mask_name(text, header)
    return text


def anonymize(text: str, full_name: str | None) -> str:
    """Mask known/labeled names and remove personal metadata in VI/EN.

    Names supplied by parsing are preferred. Labeled names are also collected
    locally, including when parsing returned null. This is a heuristic, not NER.
    Images never enter extraction; strip image markup defensively as well.
    """
    text = unicodedata.normalize("NFC", text)
    text, _, _ = redact_contacts(text)
    names = {full_name} if full_name else set()
    for line in text.splitlines():
        match = _NAME_LABEL.match(_fold(line))
        if match:
            # Prefix is ASCII after folding; find its delimiter in original text.
            names.add(re.split(r"[:：]", line, maxsplit=1)[1].split("|")[0].strip())
    for name in sorted(names, key=lambda value: (-len(value), value)):
        text = _mask_name(text, name)
    if "[TÊN]" not in text:
        # A null parse must not expose the common unlabeled name at the top.
        # Conservatively mask an alphabetic header, never infer/store an identity.
        first = next((line.strip() for line in text.splitlines() if line.strip()), "")
        if (
            re.fullmatch(r"[^\W\d_]+(?:[ \t]+[^\W\d_]+){1,5}", first)
            and not _PRIVATE_LABEL.search(_fold(first))
            and not _GENDER_PHRASE.search(_fold(first))
        ):
            text = _mask_name(text, first)
    text = _IMAGE.sub("", text)
    text = _SOCIAL_URL.sub("[LINK]", text)
    lines = []
    skip_value = False
    for line in text.splitlines():
        if not line.strip():
            continue
        if skip_value:
            skip_value = False
            continue
        folded = _fold(line)
        # Removing the whole metadata line is deliberate: unknown formatting
        # should not leak the rest of a home address or a second personal field.
        private = _PRIVATE_LABEL.search(folded)
        if private:
            skip_value = not folded[private.end() :].strip()
            continue
        if _GENDER_LINE.fullmatch(folded):
            continue
        if _ICON_PRIVATE_LINE.match(line):
            continue
        if _GENDER_PHRASE.search(folded):
            continue
        lines.append(line.strip())
    return "\n".join(line for line in lines if line).strip()
