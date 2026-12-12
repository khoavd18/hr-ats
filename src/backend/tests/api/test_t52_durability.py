"""T52: Privacy merge consent propagation and failed-CV erasure marker durability."""

from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

from sqlalchemy import func, select

from app.models import Candidate, CvFile, ErasedContact
from app.models.enums import CandidateSource, ProcessingStatus
from app.models.users import UserRole
from app.schemas.privacy import DataRequestInput
from app.services import cv_bank, privacy
from app.services.erasure import UNLINKED_FAILED_RETENTION_DAYS
from app.storage import LocalStorage


def _make_candidate(
    session,
    *,
    name: str,
    email: str,
    phone: str,
    consent_at: datetime | None,
    consent_note: str | None,
) -> Candidate:
    row = Candidate(
        full_name=name,
        email=email,
        phone=phone,
        source=CandidateSource.upload,
        consent_at=consent_at,
        consent_note=consent_note,
        retention_until=date(2027, 12, 12),
    )
    session.add(row)
    session.flush()
    return row


def test_merge_propagates_newer_consent_without_overwriting_newer_target(db_session, account):
    account.role = UserRole.lead
    t1 = datetime(2026, 10, 1, 9, 0, tzinfo=UTC)
    t2 = datetime(2026, 11, 1, 9, 0, tzinfo=UTC)

    # 1) Source has consent, target does not -> target inherits source consent.
    src_with = _make_candidate(
        db_session,
        name="Ứng viên Giả A1",
        email="merge-a1@example.invalid",
        phone="0900111001",
        consent_at=t1,
        consent_note="Đồng ý form giả v1",
    )
    tgt_empty = _make_candidate(
        db_session,
        name="Ứng viên Giả A2",
        email="merge-a2@example.invalid",
        phone="0900111002",
        consent_at=None,
        consent_note=None,
    )
    db_session.commit()
    cv_bank.merge(db_session, account, src_with.id, tgt_empty.id)
    db_session.refresh(tgt_empty)
    assert tgt_empty.consent_at == t1
    assert tgt_empty.consent_note == "Đồng ý form giả v1"

    # 2) Source has newer consent than target -> target adopts newer source consent.
    src_newer = _make_candidate(
        db_session,
        name="Ứng viên Giả B1",
        email="merge-b1@example.invalid",
        phone="0900111003",
        consent_at=t2,
        consent_note="Đồng ý mới hơn v2",
    )
    db_session.commit()
    cv_bank.merge(db_session, account, src_newer.id, tgt_empty.id)
    db_session.refresh(tgt_empty)
    assert tgt_empty.consent_at == t2
    assert tgt_empty.consent_note == "Đồng ý mới hơn v2"

    # 3) Source has older consent than target -> target keeps its own newer consent.
    src_older = _make_candidate(
        db_session,
        name="Ứng viên Giả C1",
        email="merge-c1@example.invalid",
        phone="0900111004",
        consent_at=t1,
        consent_note="Đồng ý cũ hơn",
    )
    db_session.commit()
    cv_bank.merge(db_session, account, src_older.id, tgt_empty.id)
    db_session.refresh(tgt_empty)
    assert tgt_empty.consent_at == t2
    assert tgt_empty.consent_note == "Đồng ý mới hơn v2"


def test_erased_contact_markers_wait_for_failed_review_cv_and_sweep_after_30_days(
    db_session, account, tmp_path
):
    account.role = UserRole.admin
    storage = LocalStorage(tmp_path / "t52-cv")
    now = datetime.now(UTC)

    candidate = _make_candidate(
        db_session,
        name="Ứng viên Giả Xoá",
        email="erased-failed-review@example.invalid",
        phone="0900222333",
        consent_at=now - timedelta(days=5),
        consent_note="Form giả",
    )
    failed_key = storage.put(b"synthetic unreadable pdf bytes", "application/pdf")
    failed_file = CvFile(
        candidate_id=None,
        source=CandidateSource.upload,
        status=ProcessingStatus.failed,
        storage_key=failed_key,
        original_filename="cv-loi-ocr-gia.pdf",
        mime_type="application/pdf",
        size_bytes=30,
        sha256=uuid4().hex + uuid4().hex,
        error="OCR failed synthetic",
        intake_consent_at=now - timedelta(days=1),
        intake_consent_version="v1",
        intake_consent_note="Form giả",
        intake_source_form="careers",
        intake_idempotency_hash=uuid4().hex + uuid4().hex,
        created_at=now - timedelta(hours=2),
    )
    db_session.add(failed_file)
    db_session.commit()

    # Erase the candidate while the unlinked failed CV is still awaiting manual HR review.
    req = privacy.create_request(
        db_session,
        account,
        DataRequestInput(candidate_id=candidate.id, requested_by_note="Yêu cầu giả"),
    )
    privacy.execute_request(db_session, account, req.id, storage)
    assert db_session.scalar(select(func.count()).select_from(ErasedContact)) == 2

    # Within the 30-day review window, retention must keep both the failed CV and the markers.
    privacy.enforce_retention(db_session, storage, now=now + timedelta(days=5))
    db_session.refresh(failed_file)
    assert failed_file.deleted_at is None
    assert failed_file.storage_key == failed_key
    assert (storage.root / failed_key).exists()
    assert db_session.scalar(select(func.count()).select_from(ErasedContact)) == 2

    # Past UNLINKED_FAILED_RETENTION_DAYS, retention erases the CV and prunes markers.
    privacy.enforce_retention(
        db_session,
        storage,
        now=now + timedelta(days=UNLINKED_FAILED_RETENTION_DAYS + 1),
    )
    db_session.refresh(failed_file)
    assert failed_file.deleted_at is not None
    assert failed_file.storage_key is None
    assert failed_file.original_filename is None
    assert failed_file.sha256 is None
    assert failed_file.intake_consent_at is None
    assert failed_file.intake_consent_version is None
    assert failed_file.intake_consent_note is None
    assert failed_file.intake_source_form is None
    assert failed_file.intake_idempotency_hash is None
    assert not (storage.root / failed_key).exists()
    assert db_session.scalar(select(func.count()).select_from(ErasedContact)) == 0
