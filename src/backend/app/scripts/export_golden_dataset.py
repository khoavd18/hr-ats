"""Admin CLI: export anonymized, consent-backed HR feedback into a golden eval JSONL set.

Strictly excludes personal identifiers, unconsented/expired/purged/merged candidates,
free-text HR comments, and any CV that fails `prepare_cv_for_ai` privacy checks.
Outputs deterministic `eval` and `holdout` JSONL files inside `src/ai/var/golden/`
(never committed to Git).
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import sys
import unicodedata
from collections import defaultdict
from collections.abc import Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal, cast
from uuid import UUID
from zoneinfo import ZoneInfo

from hr_ats_ai.anonymize import CVPrivacyError, prepare_cv_for_ai
from hr_ats_ai.eval.schemas import GoldenEvalCase, GoldenFeedbackSummary, Level
from hr_ats_ai.paths import AI_VAR_DIR
from hr_ats_ai.redact import redact_contacts
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.db import get_engine
from app.models.applications import AiFeedback, Application
from app.models.candidates import Candidate
from app.models.enums import ProcessingStatus
from app.models.jobs import Job

DEFAULT_GOLDEN_DIR = AI_VAR_DIR / "golden"


@dataclass(frozen=True)
class GoldenExportSummary:
    eval_cases: list[GoldenEvalCase]
    holdout_cases: list[GoldenEvalCase]
    skipped_no_consent: int
    skipped_privacy: int
    skipped_ambiguous: int
    skipped_missing_text: int


def _fold(value: str) -> str:
    return "".join(
        ch
        for ch in unicodedata.normalize("NFD", value.casefold().replace("đ", "d"))
        if not unicodedata.combining(ch)
    )


def _pseudo_id(prefix: str, raw_id: UUID, secret_key: str) -> str:
    digest = hmac.new(
        secret_key.encode("utf-8"),
        f"hr-ats:golden:{prefix}:{raw_id}".encode(),
        hashlib.sha256,
    ).hexdigest()[:12]
    return f"{prefix}_{digest}"


def _assign_split(case_id: str, holdout_ratio: float) -> Literal["eval", "holdout"]:
    if holdout_ratio <= 0.0:
        return "eval"
    if holdout_ratio >= 1.0:
        return "holdout"
    bucket = int(case_id.split("_", 1)[1][:8], 16) / 0x1_0000_0000
    return "holdout" if bucket < holdout_ratio else "eval"


def _scrub_job_text(value: str) -> str:
    redacted, _, _ = redact_contacts(value)
    return redacted.strip()


def _contains_residual_identity(
    anonymized_text: str,
    *,
    full_name: str | None,
    email: str | None,
    phone: str | None,
) -> bool:
    folded_text = _fold(anonymized_text)
    if email:
        clean_email = email.strip().casefold()
        if clean_email and clean_email in anonymized_text.casefold():
            return True
    if phone:
        digits = "".join(ch for ch in phone if ch.isdigit())
        if len(digits) >= 8:
            text_digits = "".join(ch for ch in anonymized_text if ch.isdigit())
            tail = digits[-9:] if len(digits) >= 9 else digits
            if digits in text_digits or tail in text_digits:
                return True
    if full_name:
        words = _fold(full_name).split()
        if len(words) >= 2 and " ".join(words) in " ".join(folded_text.split()):
            return True
    return False


def _resolve_consensus_level(
    application: Application,
    feedback_rows: list[AiFeedback],
    *,
    min_votes: int,
) -> tuple[Level | None, int, int]:
    if len(feedback_rows) < min_votes:
        return None, 0, 0
    votes: list[str] = []
    agree_count = 0
    disagree_count = 0
    for row in feedback_rows:
        if row.verdict == "agree":
            if application.ai_level is None:
                return None, 0, 0
            votes.append(application.ai_level.value)
            agree_count += 1
        elif row.verdict == "disagree":
            if row.corrected_level is None:
                return None, 0, 0
            votes.append(row.corrected_level.value)
            disagree_count += 1
        else:
            return None, 0, 0
    unique_votes = set(votes)
    if len(unique_votes) != 1:
        return None, agree_count, disagree_count
    level = cast(Level, next(iter(unique_votes)))
    return level, agree_count, disagree_count


def export_golden_cases(
    session: Session,
    settings: Settings,
    *,
    min_votes: int = 1,
    max_cases: int = 500,
    holdout_ratio: float = 0.2,
) -> GoldenExportSummary:
    """Build anonymized, consent-backed evaluation cases from DB HR feedback."""
    if min_votes < 1:
        raise ValueError("min_votes must be >= 1")
    if max_cases < 1:
        raise ValueError("max_cases must be >= 1")
    if not 0.0 <= holdout_ratio <= 1.0:
        raise ValueError("holdout_ratio must be within [0.0, 1.0]")

    today = datetime.now(ZoneInfo(settings.tz)).date()
    secret_key = settings.secret_key.get_secret_value()

    feedback_rows = list(
        session.scalars(
            select(AiFeedback)
            .where(AiFeedback.deleted_at.is_(None))
            .order_by(AiFeedback.application_id, AiFeedback.id)
        )
    )
    by_application: dict[UUID, list[AiFeedback]] = defaultdict(list)
    for fb in feedback_rows:
        by_application[fb.application_id].append(fb)

    if not by_application:
        return GoldenExportSummary([], [], 0, 0, 0, 0)

    rows = session.execute(
        select(Application, Candidate, Job)
        .join(Candidate, Candidate.id == Application.candidate_id)
        .join(Job, Job.id == Application.job_id)
        .where(
            Application.id.in_(list(by_application.keys())),
            Application.deleted_at.is_(None),
            Application.ai_status == ProcessingStatus.done,
            Candidate.deleted_at.is_(None),
            Candidate.purged_at.is_(None),
            Candidate.purge_pending_at.is_(None),
            Candidate.expired_at.is_(None),
            Candidate.merged_into_id.is_(None),
            Candidate.retention_until >= today,
        )
        .order_by(Application.created_at, Application.id)
    ).all()

    eval_cases: list[GoldenEvalCase] = []
    holdout_cases: list[GoldenEvalCase] = []
    skipped_no_consent = 0
    skipped_privacy = 0
    skipped_ambiguous = 0
    skipped_missing_text = 0

    for application, candidate, job in rows:
        if len(eval_cases) + len(holdout_cases) >= max_cases:
            break
        if candidate.consent_at is None:
            skipped_no_consent += 1
            continue

        app_feedback = by_application[application.id]
        expected_level, agree_count, disagree_count = _resolve_consensus_level(
            application, app_feedback, min_votes=min_votes
        )
        if expected_level is None:
            skipped_ambiguous += 1
            continue

        raw_anon = (candidate.anonymized_text or "").strip()
        must_have = [item for item in (_scrub_job_text(x) for x in (job.must_have or [])) if item]
        nice_to_have = [
            item for item in (_scrub_job_text(x) for x in (job.nice_to_have or [])) if item
        ]
        job_title = _scrub_job_text(job.title or "")
        job_description = _scrub_job_text(job.description or "")
        if not raw_anon or not must_have or not job_title or not job_description:
            skipped_missing_text += 1
            continue

        try:
            clean_cv = prepare_cv_for_ai(raw_anon, candidate.full_name).strip()
        except CVPrivacyError:
            skipped_privacy += 1
            continue

        if not clean_cv or _contains_residual_identity(
            clean_cv,
            full_name=candidate.full_name,
            email=candidate.email,
            phone=candidate.phone,
        ):
            skipped_privacy += 1
            continue

        case_id = _pseudo_id("case", application.id, secret_key)
        job_ref = _pseudo_id("job", job.id, secret_key)
        split = _assign_split(case_id, holdout_ratio)

        case = GoldenEvalCase(
            case_id=case_id,
            split=split,
            job_ref=job_ref,
            job_title=job_title,
            job_description=job_description,
            must_have=must_have,
            nice_to_have=nice_to_have,
            anonymized_cv_text=clean_cv,
            expected_level=expected_level,
            feedback=GoldenFeedbackSummary(
                total_votes=agree_count + disagree_count,
                agree_count=agree_count,
                disagree_count=disagree_count,
                stage=application.stage.value,
                rejected_reason_code=application.rejected_reason_code,
            ),
            baseline_ai_level=(
                cast(Level, application.ai_level.value) if application.ai_level else None
            ),
            baseline_ai_score=application.ai_score,
            baseline_ai_model=application.ai_model,
            baseline_ai_prompt_version=application.ai_prompt_version,
        )
        if split == "holdout":
            holdout_cases.append(case)
        else:
            eval_cases.append(case)

    return GoldenExportSummary(
        eval_cases=eval_cases,
        holdout_cases=holdout_cases,
        skipped_no_consent=skipped_no_consent,
        skipped_privacy=skipped_privacy,
        skipped_ambiguous=skipped_ambiguous,
        skipped_missing_text=skipped_missing_text,
    )


def write_golden_jsonl(path: Path, cases: Sequence[GoldenEvalCase]) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    lines = [case.model_dump_json() for case in cases]
    content = ("\n".join(lines) + "\n") if lines else ""
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(path)
    return path


@contextmanager
def _export_session(settings: Settings):
    with Session(get_engine(settings.database_url)) as session:
        yield session


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_GOLDEN_DIR,
        help="Thư mục lưu file JSONL (mặc định: src/ai/var/golden, không commit vào Git).",
    )
    parser.add_argument(
        "--min-votes",
        type=int,
        default=1,
        help="Số lượt phản hồi HR đồng thuận tối thiểu cho mỗi hồ sơ (mặc định: 1).",
    )
    parser.add_argument(
        "--max-cases",
        type=int,
        default=500,
        help="Giới hạn số mẫu tối đa mỗi lần xuất (mặc định: 500).",
    )
    parser.add_argument(
        "--holdout-ratio",
        type=float,
        default=0.2,
        help="Tỉ lệ tập giữ lại (holdout) tách xác định theo case_id (mặc định: 0.2).",
    )
    args = parser.parse_args(argv)
    try:
        settings = Settings()
        with _export_session(settings) as session:
            summary = export_golden_cases(
                session,
                settings,
                min_votes=args.min_votes,
                max_cases=args.max_cases,
                holdout_ratio=args.holdout_ratio,
            )
        eval_path = write_golden_jsonl(args.out_dir / "golden-eval.jsonl", summary.eval_cases)
        holdout_path = write_golden_jsonl(
            args.out_dir / "golden-holdout.jsonl", summary.holdout_cases
        )
        print(
            json.dumps(
                {
                    "status": "ok",
                    "exported_eval": len(summary.eval_cases),
                    "exported_holdout": len(summary.holdout_cases),
                    "skipped_no_consent": summary.skipped_no_consent,
                    "skipped_privacy": summary.skipped_privacy,
                    "skipped_ambiguous": summary.skipped_ambiguous,
                    "skipped_missing_text": summary.skipped_missing_text,
                    "eval_path": str(eval_path),
                    "holdout_path": str(holdout_path),
                },
                ensure_ascii=False,
            )
        )
        return 0
    except Exception as exc:
        print(json.dumps({"status": "error", "error": type(exc).__name__}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
