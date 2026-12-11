"""Strict domain-based VN recruiting channel detection and subject cleanup."""

import re
import unicodedata
from email.utils import parseaddr
from typing import Literal

InboundChannel = Literal[
    "topcv",
    "vietnamworks",
    "linkedin",
    "itviec",
    "careerviet",
    "glints",
    "direct_email",
]

INBOUND_CHANNELS: tuple[InboundChannel, ...] = (
    "topcv",
    "vietnamworks",
    "linkedin",
    "itviec",
    "careerviet",
    "glints",
    "direct_email",
)

_DOMAIN_CHANNELS: tuple[tuple[str, InboundChannel], ...] = (
    ("topcv.vn", "topcv"),
    ("vietnamworks.com", "vietnamworks"),
    ("linkedin.com", "linkedin"),
    ("itviec.com", "itviec"),
    ("careerviet.vn", "careerviet"),
    ("careerbuilder.vn", "careerviet"),
    ("glints.com", "glints"),
)

_NOREPLY_EXACT = frozenset(
    {
        "noreply",
        "donotreply",
        "noresponse",
        "mailerdaemon",
        "postmaster",
        "bounce",
        "bounces",
        "autobounce",
        "notification",
        "notifications",
    }
)

_NOREPLY_TOKEN = re.compile(r"(?:^|[-_.])(?:no[-_.]?reply|do[-_.]?not[-_.]?reply)(?:$|[-_.])")

# PostgreSQL POSIX ERE matching automated/no-reply local parts so recover_intake avoids
# re-locking suppressed rows indefinitely while staying responsive if HR edits candidate.email.
NOREPLY_SQL_PATTERN = (
    r"^([^@+]*[-_.])?(no[-_.]?reply|do[-_.]?not[-_.]?reply)([-_.+][^@]*)?@"
    r"|^(no[-_.]?response|mailer[-_.]?daemon|postmaster|(auto[-_.]?)?bounces?|notifications?)(\+[^@]*)?@"
)

_LEADING_PREFIX = re.compile(
    r"^\s*(?:"
    r"(?:re|fwd?|tr|chuyển\s+tiếp)\s*[:：]"
    r"|\[\s*(?:topcv|vietnamworks|linkedin|itviec|careerviet|careerbuilder|glints)\s*\](?:\s*[:：\-–—])?"
    r")\s*",
    re.IGNORECASE,
)


def _extract_address(raw: str) -> tuple[str, str] | None:
    addr = parseaddr(raw)[1].strip().lower()
    if addr.count("@") != 1 or any(char.isspace() for char in addr):
        return None
    local, domain = addr.split("@", 1)
    domain = domain.rstrip(".")
    if not local or len(local) > 64 or not domain or domain.startswith(".") or ".." in domain:
        return None
    return local, domain


def detect_inbound_channel(sender: str) -> InboundChannel:
    """Classify an inbound email sender strictly by exact domain or subdomain."""
    parsed = _extract_address(sender)
    if parsed is None:
        return "direct_email"
    _, domain = parsed
    for base, channel in _DOMAIN_CHANNELS:
        if domain == base or domain.endswith("." + base):
            return channel
    return "direct_email"


def is_noreply_sender(address: str) -> bool:
    """Return True for automated/no-reply addresses that must not receive auto-receipts."""
    parsed = _extract_address(address)
    if parsed is None:
        return False
    base_local = parsed[0].split("+", 1)[0]
    compact = re.sub(r"[._-]+", "", base_local)
    return compact in _NOREPLY_EXACT or bool(_NOREPLY_TOKEN.search(base_local))


def clean_job_subject(subject: str) -> str:
    """Normalize NFC and strip repeated reply/forward prefixes and VN job-board tags."""
    cleaned = unicodedata.normalize("NFC", subject).strip()
    while cleaned:
        updated = _LEADING_PREFIX.sub("", cleaned, count=1).strip()
        if updated == cleaned:
            break
        cleaned = updated
    return cleaned
