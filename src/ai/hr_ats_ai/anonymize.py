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


# Bounded possessive horizontal lead prevents quadratic ReDoS on repeated bullets/icons
# and prevents anchors from crossing line breaks.
_ICON = r"[\U0001F100-\U0001FAFF\u2600-\u27BF\u25AA-\u25CF\u2023\u25E6\u2043\uFE0E\uFE0F]"
_LEAD = rf"(?:{_ICON}[ \t]*+){{0,4}}+"
_STRIP_LEAD = re.compile(rf"^[ \t]*+{_LEAD}")
_NAME_LABEL = re.compile(
    rf"^[ \t]*+{_LEAD}(?:ho(?: va)? ten|full name|name)[ \t]*[:：][ \t]*", re.I
)
_PRIVATE_LABEL = re.compile(
    rf"(?:^|[|;•])[ \t]*+{_LEAD}(?:ngay sinh|nam sinh|sinh ngay|sinh nam|tuoi|gioi tinh|"
    r"tinh trang hon nhan|tinh trang gia dinh|hon nhan|"
    r"quoc tich|nationality|que quan|nguyen quan|hometown|noi sinh|place of birth|"
    r"dan toc|ethnicity|ton giao|religion|"
    r"chieu cao|height|can nang|weight|"
    r"nguoi tham chieu|tham chieu|references?|"
    r"facebook|zalo|linkedin|github|portfolio|website|"
    r"dia chi(?: nha| thuong tru| tam tru| hien tai)?|dia diem|location|city|"
    r"noi o|noi cu tru|ho khau|date of birth|birth date|dob|year of birth|age|"
    r"gender|sex|marital status|home address|address|residence)\b"
    r"(?:[ \t]*[:：=\-]|[ \t]+(?=\d)|[ \t]*$)",
    re.I,
)
_REFEREE_SECTION = re.compile(
    rf"^[ \t]*+{_LEAD}(?:nguoi tham chieu|tham chieu|references?)[ \t]*[:：]?[ \t]*$",
    re.I,
)
_GENDER_LINE = re.compile(rf"^[ \t]*+{_LEAD}(?:nam|nu|male|female|man|woman)[ \t]*[.!]?[ \t]*$")
_ICON_PRIVATE_LINE = re.compile(r"^[ \t]*+(?:🎂|🏠|🏡|📍|⚤|♂|♀|⚧)(?:[\uFE0E\uFE0F]|[ \t])*+")
_GENDER_PHRASE = re.compile(
    r"\b(?:toi la|ung vien|i am|candidate)\s+(?:nam|nu|male|female)\b"
    r"|\b\d{1,3}\s*(?:tuoi|years? old)\b"
)
_SOCIAL_URL = re.compile(
    r"(?i)(?<![\w.-])(?:https?://)?(?:[a-z0-9-]+\.)*"
    r"(?:facebook\.com|fb\.com|fb\.me|linkedin\.com|instagram\.com|"
    r"tiktok\.com|twitter\.com|x\.com|zalo\.me|github\.com|gitlab\.com)"
    r"(?:/[^\s<>]*)?(?![\w.])"
)
_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>", re.I)
_PROFESSIONAL_SECTION = re.compile(
    rf"^[ \t]*+{_LEAD}(?:ky nang|skills?|kinh nghiem(?: lam viec)?|work experience|experience|"
    r"hoc van|education|ngon ngu|languages?|du an|projects?|chung chi|certifications?|"
    r"chuc danh|vi tri hien tai|current title|so nam kinh nghiem|years of experience|"
    r"muc tieu(?: nghe nghiep)?|career objective|objective|"
    r"professional summary|summary|profile|tom tat|gioi thieu(?: ban than)?|about me|"
    r"hoat dong|activities|giai thuong|awards|so thich|hobbies|interests)"
    r"(?:[ \t]*[:：]|[ \t]*$)",
    re.I,
)
_HEADER_PREFIX = re.compile(
    rf"^[ \t]*+{_LEAD}(?:cv|curriculum vitae|resume|ho so ung tuyen|ho so ca nhan|so yeu ly lich|"
    r"topcv|vietnamworks|itviec|careerviet|careerbuilder|glints|linkedin)[ \t]*[:：\-–—|][ \t]*",
    re.I,
)
_ROLE_HINT = re.compile(
    r"\b(?:lap trinh|ky su|chuyen vien|nhan vien|ke toan|thuc tap|truong phong|giam doc|"
    r"developer|engineer|manager|specialist|designer|analyst|intern|leader|director|"
    r"architect|tester|qa|qc|devops|backend|frontend|fullstack|data|product|sales|marketing)\b",
    re.I,
)
_PLAIN_NAME = re.compile(r"[^\W\d_]+(?:[ \t]+[^\W\d_]+){1,5}")

# Reject these documents instead of guessing how many following lines are private.
# Match personal-field labels and self-disclosures, not professional terms such as
# "healthcare software", "medical device engineering", "tax accounting" or "bảo hiểm xã hội 5 năm".
_RESTRICTED = re.compile(
    rf"(?:^|[\n|;•])[ \t]*+{_LEAD}(?:cccd|cmnd|can cuoc(?: cong dan)?|"
    r"ho chieu|passport(?: number)?|"
    r"identity (?:card|number)|national id|ssn|social security(?: number)?|"
    r"ma so thue(?: ca nhan)?|tax (?:id|code|identification)(?: number)?|"
    r"(?:so )?bao hiem xa hoi|(?:so )?bao hiem y te|"
    r"social insurance(?: number)?|health insurance(?: number)?|"
    r"mst|(?:so )?bhxh|(?:so )?bhyt|"
    r"so (?:tai khoan|tk)|bank account(?: number)?|account number|iban)\b"
    r"(?:[ \t]*[:：=\-]|[ \t]+(?=\d{6,}|\[phone\]|[a-z]{1,2}\d{7,15}\b)|[ \t]*$)"
    rf"|(?:^|[\n|;•])[ \t]*+{_LEAD}(?:suc khoe|tinh trang suc khoe|benh an|"
    r"health(?: status)?|medical (?:condition|record)s?)\b(?:[ \t]*[:：=\-]|[ \t]*$)"
    r"|\b(?:toi|i)\s+(?:duoc chan doan|mac benh|bi benh|have been diagnosed|was diagnosed)\b"
    r"|\b(?:tien su benh|diagnosed with|medical history)\b"
    r"|\b[a-z]{1,2}\d{7,9}\b|\b[a-z]{2}\d{13}\b|\b(?:\d[ \t]*){12,19}\b",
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
            rf"^[ \t]*+{_LEAD}(?:dia chi(?: nha| thuong tru| tam tru| hien tai)?|"
            r"dia diem|location|city|home address|address)[ \t]*[:：]",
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


def _strip_leading_icons(value: str) -> str:
    return _STRIP_LEAD.sub("", value).strip()


def prepare_cv_for_ai(text: str, full_name: str | None) -> str:
    text, _, _ = redact_contacts(text)
    require_safe_cv(text)
    text = anonymize(text, full_name)
    # A generic CV heading (or an old redaction of that heading) must not hide
    # the next unlabeled name from the header heuristic. Never infer an identity.
    for line in text.splitlines():
        header = _strip_leading_icons(line.strip())
        if not header:
            continue
        folded_header = _fold(header)
        if _PROFESSIONAL_SECTION.match(folded_header):
            break
        if _HEADER_PREFIX.match(folded_header):
            remainder = re.split(r"[:：\-–—|]", header, maxsplit=1)[1].strip()
            segments = [
                _strip_leading_icons(part)
                for part in re.split(r"[\-–—|]", remainder)
                if _strip_leading_icons(part)
            ]
            if not segments:
                continue
            target = (
                segments[-1]
                if len(segments) >= 2 and _ROLE_HINT.search(_fold(segments[0]))
                else segments[0]
            )
            if _PLAIN_NAME.fullmatch(target) and not _PROFESSIONAL_SECTION.match(_fold(target)):
                text = _mask_name(text, target)
            continue
        if _PLAIN_NAME.fullmatch(header):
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
            raw_value = re.split(r"[:：]", line, maxsplit=1)[1]
            names.add(re.split(r"[|;•]", raw_value, maxsplit=1)[0].strip())
    for name in sorted(names, key=lambda value: (-len(value), value)):
        text = _mask_name(text, name)
    if "[TÊN]" not in text:
        # A null parse must not expose the common unlabeled name at the top.
        # Conservatively mask an alphabetic header, never infer/store an identity.
        first_raw = next((line.strip() for line in text.splitlines() if line.strip()), "")
        first = _strip_leading_icons(first_raw)
        if (
            _PLAIN_NAME.fullmatch(first)
            and not _PRIVATE_LABEL.search(_fold(first))
            and not _GENDER_PHRASE.search(_fold(first))
        ):
            text = _mask_name(text, first)
    text = _IMAGE.sub("", text)
    text = _SOCIAL_URL.sub("[LINK]", text)
    lines = []
    skip_value = False
    skip_section = False
    for line in text.splitlines():
        if not line.strip():
            continue
        folded = _fold(line)
        if skip_section:
            if _PROFESSIONAL_SECTION.match(folded):
                skip_section = False
            else:
                continue
        if skip_value:
            skip_value = False
            continue
        if _REFEREE_SECTION.fullmatch(folded):
            skip_section = True
            continue
        # Removing the whole metadata line is deliberate: unknown formatting
        # should not leak the rest of a home address or a second personal field.
        private = _PRIVATE_LABEL.search(folded)
        if private:
            skip_value = not folded[private.end() :].strip()
            continue
        if _GENDER_LINE.fullmatch(folded):
            continue
        icon_private = _ICON_PRIVATE_LINE.match(line)
        if icon_private:
            skip_value = not line[icon_private.end() :].strip()
            continue
        if _GENDER_PHRASE.search(folded):
            continue
        lines.append(line.strip())
    return "\n".join(line for line in lines if line).strip()
