"""T55: DB tests for anonymized, consent-backed HR feedback golden dataset export."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

from hr_ats_ai.eval.run_score_eval import load_golden_jsonl

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.applications import AiFeedback, Application
from app.models.candidates import Candidate
from app.models.enums import (
    AiLevel,
    ApplicationStage,
    HiringUnitKind,
    JobStatus,
    ProcessingStatus,
)
from app.models.jobs import HiringUnit, Job
from app.models.users import User, UserRole
from app.scripts.export_golden_dataset import export_golden_cases, write_golden_jsonl


def _make_user(db_session, suffix: str) -> User:
    user = User(
        email=f"t55-{suffix}@example.invalid",
        full_name=f"HR Giả {suffix}",
        role=UserRole.recruiter,
        password_hash=hash_password("SyntheticPass123!"),
    )
    db_session.add(user)
    db_session.flush()
    return user


_DEFAULT_CONSENT = object()


def _make_candidate(
    db_session,
    *,
    full_name: str,
    email: str,
    phone: str,
    anonymized_text: str,
    consent_at: datetime | None | object = _DEFAULT_CONSENT,
    deleted_at: datetime | None = None,
    purged_at: datetime | None = None,
    purge_pending_at: datetime | None = None,
    expired_at: datetime | None = None,
    retention_until: date | None = None,
) -> Candidate:
    resolved_consent = datetime.now(UTC) if consent_at is _DEFAULT_CONSENT else consent_at
    cand = Candidate(
        full_name=full_name,
        email=email.lower(),
        phone=phone,
        anonymized_text=anonymized_text,
        consent_at=resolved_consent,
        consent_note="Đồng ý tổng hợp kiểm thử nội bộ.",
        deleted_at=deleted_at,
        purged_at=purged_at,
        purge_pending_at=purge_pending_at,
        expired_at=expired_at,
        retention_until=retention_until or (date.today() + timedelta(days=365)),
    )
    db_session.add(cand)
    db_session.flush()
    return cand


def test_export_golden_dataset_enforces_consent_privacy_consensus_and_determinism(
    db_session, tmp_path: Path
):
    u1 = _make_user(db_session, "u1")
    u2 = _make_user(db_session, "u2")
    unit = HiringUnit(name="Khối Kỹ thuật Giả", kind=HiringUnitKind.department)
    db_session.add(unit)
    db_session.flush()

    job = Job(
        hiring_unit_id=unit.id,
        title="Kỹ sư Backend Python",
        description="Phát triển API. Liên hệ tuyển dụng hr-secret@example.invalid hoặc 0901234567.",
        must_have=["Python", "PostgreSQL"],
        nice_to_have=["Docker"],
        status=JobStatus.open,
        owner_id=u1.id,
    )
    db_session.add(job)
    db_session.flush()

    clean_cv_a = (
        "Chức danh: Kỹ sư phần mềm Backend\n"
        "Số năm kinh nghiệm: 5 năm\n"
        "Kỹ năng: Python, FastAPI, PostgreSQL, Docker.\n"
        + ("Kinh nghiệm xây dựng dịch vụ web chịu tải cao. " * 6)
    )
    clean_cv_b = (
        "Chức danh: Chuyên viên Dữ liệu\n"
        "Số năm kinh nghiệm: 3 năm\n"
        "Kỹ năng: Python, SQL, PostgreSQL, ETL.\n"
        + ("Kinh nghiệm thiết kế kho dữ liệu và tối ưu truy vấn SQL. " * 6)
    )

    # 1. Consented + agree feedback → exported with ai_level="high".
    c_agree = _make_candidate(
        db_session,
        full_name="Trần Minh Giả",
        email="agree@example.invalid",
        phone="0911000111",
        anonymized_text=clean_cv_a,
    )
    app_agree = Application(
        candidate_id=c_agree.id,
        job_id=job.id,
        owner_id=u1.id,
        stage=ApplicationStage.interview,
        ai_status=ProcessingStatus.done,
        ai_level=AiLevel.high,
        ai_score=88,
        ai_model="fake-v1",
        ai_prompt_version="score_cv/v1",
    )
    db_session.add(app_agree)
    db_session.flush()
    db_session.add(
        AiFeedback(
            application_id=app_agree.id,
            user_id=u1.id,
            verdict="agree",
            comment="Ghi chú nội bộ có chứa bí mật KHÔNG ĐƯỢC XUẤT 0999888777",
        )
    )

    # 2. Consented + 2 agreeing disagree feedbacks → exported with corrected_level="medium".
    c_disagree = _make_candidate(
        db_session,
        full_name="Lê Thị Mẫu",
        email="disagree@example.invalid",
        phone="0911000222",
        anonymized_text=clean_cv_b,
    )
    app_disagree = Application(
        candidate_id=c_disagree.id,
        job_id=job.id,
        owner_id=u1.id,
        stage=ApplicationStage.rejected,
        rejected_reason="Lý do tự do có tên ứng viên Lê Thị Mẫu",
        rejected_reason_code="missing_skills",
        ai_status=ProcessingStatus.done,
        ai_level=AiLevel.high,
        ai_score=82,
        ai_model="fake-v1",
        ai_prompt_version="score_cv/v1",
    )
    db_session.add(app_disagree)
    db_session.flush()
    for reviewer in (u1, u2):
        db_session.add(
            AiFeedback(
                application_id=app_disagree.id,
                user_id=reviewer.id,
                verdict="disagree",
                corrected_level=AiLevel.medium,
                comment="Comment riêng tư cần loại bỏ",
            )
        )

    # 3. Conflicting feedback (high vs low) → skipped_ambiguous.
    c_conflict = _make_candidate(
        db_session,
        full_name="Phạm Xung Đột",
        email="conflict@example.invalid",
        phone="0911000333",
        anonymized_text=clean_cv_a,
    )
    app_conflict = Application(
        candidate_id=c_conflict.id,
        job_id=job.id,
        owner_id=u1.id,
        ai_status=ProcessingStatus.done,
        ai_level=AiLevel.high,
        ai_score=80,
    )
    db_session.add(app_conflict)
    db_session.flush()
    db_session.add(
        AiFeedback(
            application_id=app_conflict.id,
            user_id=u1.id,
            verdict="agree",
        )
    )
    db_session.add(
        AiFeedback(
            application_id=app_conflict.id,
            user_id=u2.id,
            verdict="disagree",
            corrected_level=AiLevel.low,
        )
    )

    # 4. Missing consent_at → skipped_no_consent.
    c_no_consent = _make_candidate(
        db_session,
        full_name="Đỗ Thiếu Đồng Ý",
        email="noconsent@example.invalid",
        phone="0911000444",
        anonymized_text=clean_cv_a,
        consent_at=None,
    )
    app_no_consent = Application(
        candidate_id=c_no_consent.id,
        job_id=job.id,
        owner_id=u1.id,
        ai_status=ProcessingStatus.done,
        ai_level=AiLevel.high,
        ai_score=85,
    )
    db_session.add(app_no_consent)
    db_session.flush()
    db_session.add(AiFeedback(application_id=app_no_consent.id, user_id=u1.id, verdict="agree"))

    # 5. Forbidden sensitive data in legacy anonymized_text → fail-closed skipped_privacy.
    c_private = _make_candidate(
        db_session,
        full_name="Vũ Nhạy Cảm",
        email="sensitive@example.invalid",
        phone="0911000555",
        anonymized_text=clean_cv_a + "\nCCCD: 012345678901\n",
    )
    app_private = Application(
        candidate_id=c_private.id,
        job_id=job.id,
        owner_id=u1.id,
        ai_status=ProcessingStatus.done,
        ai_level=AiLevel.medium,
        ai_score=65,
    )
    db_session.add(app_private)
    db_session.flush()
    db_session.add(AiFeedback(application_id=app_private.id, user_id=u1.id, verdict="agree"))

    # 6. Purged / expired candidate → filtered out at SQL boundary.
    c_purged = _make_candidate(
        db_session,
        full_name="Bùi Đã Xoá",
        email=f"purged-{uuid4().hex[:6]}@example.invalid",
        phone="0911000666",
        anonymized_text=clean_cv_a,
        purged_at=datetime.now(UTC),
    )
    app_purged = Application(
        candidate_id=c_purged.id,
        job_id=job.id,
        owner_id=u1.id,
        ai_status=ProcessingStatus.done,
        ai_level=AiLevel.high,
        ai_score=90,
    )
    db_session.add(app_purged)
    db_session.flush()
    db_session.add(AiFeedback(application_id=app_purged.id, user_id=u1.id, verdict="agree"))
    db_session.commit()

    settings = get_settings()
    summary_1 = export_golden_cases(db_session, settings, holdout_ratio=0.5)
    summary_2 = export_golden_cases(db_session, settings, holdout_ratio=0.5)

    all_cases = summary_1.eval_cases + summary_1.holdout_cases
    assert len(all_cases) == 2
    assert summary_1.skipped_no_consent == 1
    assert summary_1.skipped_privacy == 1
    assert summary_1.skipped_ambiguous == 1
    assert summary_1.skipped_missing_text == 0

    # Deterministic split and pseudonymized IDs across re-runs.
    assert [c.case_id for c in summary_1.eval_cases] == [c.case_id for c in summary_2.eval_cases]
    assert [c.case_id for c in summary_1.holdout_cases] == [
        c.case_id for c in summary_2.holdout_cases
    ]

    by_expected = {c.expected_level: c for c in all_cases}
    assert set(by_expected.keys()) == {"high", "medium"}
    assert by_expected["high"].feedback.agree_count == 1
    assert by_expected["medium"].feedback.disagree_count == 2
    assert by_expected["medium"].feedback.rejected_reason_code == "missing_skills"

    # Write JSONL and verify round-trip + zero PII / raw UUIDs / free-text comments.
    jsonl_path = write_golden_jsonl(tmp_path / "all.jsonl", all_cases)
    loaded = load_golden_jsonl(jsonl_path)
    assert len(loaded) == 2

    raw_dump = jsonl_path.read_text(encoding="utf-8")
    forbidden_tokens = [
        "Trần Minh Giả",
        "Lê Thị Mẫu",
        "agree@example.invalid",
        "disagree@example.invalid",
        "hr-secret@example.invalid",
        "0901234567",
        "0911000111",
        "0911000222",
        "0999888777",
        "KHÔNG ĐƯỢC XUẤT",
        "Comment riêng tư",
        "Lý do tự do",
        "012345678901",
        str(c_agree.id),
        str(c_disagree.id),
        str(app_agree.id),
        str(app_disagree.id),
        str(job.id),
        str(u1.id),
    ]
    for token in forbidden_tokens:
        assert token not in raw_dump, f"Forbidden token leaked in golden export: {token!r}"
