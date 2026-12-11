"""T42: opt-in CV form intake (W6) on real PostgreSQL with synthetic files and consent metadata."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock
from uuid import UUID

import pytest
from hr_ats_ai.extract import ExtractResult
from sqlalchemy import select

from app.api.cv_files import storage_dependency
from app.core.config import get_settings
from app.models import AuditLog, Candidate, CvFile
from app.models.enums import CandidateSource, ExtractionMethod, JobStatus, ProcessingStatus
from app.models.users import UserRole
from app.services.erasure import erase_unlinked_file, record_erased_contacts
from app.services.privacy import freeze_candidate, purge_candidate
from app.storage import LocalStorage
from app.workers import tasks
from tests.api.test_integration_tokens import service_headers
from tests.api.test_pipeline import seed_records
from tests.cv_helpers import PDF, docx_bytes


@pytest.fixture
def intake_env(app, db_session, account, tmp_path, monkeypatch):
    account.role = UserRole.admin
    db_session.flush()
    data = seed_records(db_session, account)
    data.job.status = JobStatus.open
    storage = LocalStorage(tmp_path / "t42")
    settings = get_settings().model_copy(
        update={"storage_local_dir": storage.root, "integration_cv_intake_enabled": True}
    )
    app.dependency_overrides[storage_dependency] = lambda: storage
    app.dependency_overrides[get_settings] = lambda: settings
    monkeypatch.setattr(tasks, "get_settings", lambda: settings)
    dispatched = Mock()
    monkeypatch.setattr(tasks.process_cv_file, "delay", dispatched)
    db_session.commit()
    _, headers = service_headers(db_session, account, ["cv:upload"])
    return data, storage, settings, headers, dispatched


def _valid_form(job_id: UUID | None = None, **overrides: str) -> dict[str, str]:
    fields = {
        "consent_accepted": "true",
        "consent_at": (datetime.now(UTC) - timedelta(minutes=5)).isoformat(),
        "consent_version": "privacy-2026-v1",
        "consent_note": "Synthetic candidate ticked consent box on Tally form",
        "source_form": "tally",
    }
    if job_id is not None:
        fields["job_id"] = str(job_id)
    fields.update(overrides)
    return fields


def test_cv_form_intake_denied_403_by_default_and_writes_denied_audit(client, db_session, account):
    _, headers = service_headers(db_session, account, ["cv:upload"])
    res = client.post("/api/v1/integrations/cv-files", headers=headers)
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "FORBIDDEN"
    audit = db_session.scalar(
        select(AuditLog)
        .where(AuditLog.action == "integration.access")
        .order_by(AuditLog.occurred_at.desc())
    )
    assert audit is not None
    assert audit.details == {"scope": "cv:upload", "authorized": False}


@pytest.mark.parametrize(
    ("overrides", "expected_code"),
    [
        ({"consent_accepted": "false"}, "CONSENT_REQUIRED"),
        ({"consent_accepted": ""}, "CONSENT_REQUIRED"),
        ({"consent_at": "2026-12-11T10:00:00"}, "INVALID_CONSENT"),
        (
            {"consent_at": (datetime.now(UTC) + timedelta(minutes=10)).isoformat()},
            "INVALID_CONSENT",
        ),
        (
            {"consent_at": (datetime.now(UTC) - timedelta(days=35)).isoformat()},
            "INVALID_CONSENT",
        ),
        ({"consent_version": "   "}, "INVALID_CONSENT"),
        ({"consent_version": "hr@example.invalid"}, "INVALID_CONSENT"),
        ({"source_form": "bad form with spaces"}, "VALIDATION_ERROR"),
        ({"consent_note": "line1\nline2"}, "INVALID_CONSENT"),
        ({"extra_field": "unexpected"}, "VALIDATION_ERROR"),
    ],
)
def test_cv_form_intake_rejects_invalid_consent_and_extra_fields(
    client, intake_env, overrides, expected_code
):
    data, _, _, headers, dispatched = intake_env
    res = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers,
        files={"file": ("synthetic-cv.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id, **overrides),
    )
    assert res.status_code == 422, res.text
    assert res.json()["error"]["code"] == expected_code
    dispatched.assert_not_called()


def test_cv_form_intake_rejects_closed_job_and_unauthorized_recruiter(
    client, db_session, account, intake_env
):
    data, _, _, headers, dispatched = intake_env
    data.job.status = JobStatus.closed
    db_session.commit()
    closed = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers,
        files={"file": ("synthetic-cv.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id),
    )
    assert closed.status_code == 409
    assert closed.json()["error"]["code"] == "JOB_NOT_OPEN"

    data.job.status = JobStatus.open
    account.role = UserRole.recruiter
    data.job.owner_id = data.other.id
    db_session.commit()
    forbidden = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers,
        files={"file": ("synthetic-cv.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id),
    )
    assert forbidden.status_code == 403
    dispatched.assert_not_called()


def test_cv_form_intake_upload_idempotency_sha_dedupe_and_metadata_audit(
    client, db_session, intake_env
):
    data, _, _, headers, dispatched = intake_env
    idem_headers = headers | {"Idempotency-Key": "tally-sub-001"}
    secret_note = "PRIVATE_CONSENT_NOTE_MUST_NOT_BE_AUDITED"
    first = client.post(
        "/api/v1/integrations/cv-files",
        headers=idem_headers,
        files={"file": ("applicant-realname.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id, consent_note=secret_note),
    )
    assert first.status_code == 201, first.text
    assert first.headers["cache-control"] == "no-store"
    payload = first.json()
    assert payload["status"] == "pending"
    assert payload["deduplicated"] is False
    cv_id = UUID(payload["cv_file_id"])
    dispatched.assert_called_once_with(str(cv_id))

    row = db_session.get_one(CvFile, cv_id)
    assert row.source == CandidateSource.form
    assert row.uploaded_by is None
    assert row.intake_consent_version == "privacy-2026-v1"
    assert row.intake_consent_note == secret_note
    assert row.intake_source_form == "tally"
    assert row.intake_idempotency_hash is not None
    assert "tally-sub-001" not in row.intake_idempotency_hash

    # Idempotency retry returns same file without second Celery dispatch.
    retry = client.post(
        "/api/v1/integrations/cv-files",
        headers=idem_headers,
        files={"file": ("applicant-realname.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id, consent_note=secret_note),
    )
    assert retry.status_code == 201
    assert retry.json() == {"cv_file_id": str(cv_id), "status": "pending", "deduplicated": True}
    assert dispatched.call_count == 1

    # Reusing same idempotency key with different file content raises 409 conflict.
    conflict = client.post(
        "/api/v1/integrations/cv-files",
        headers=idem_headers,
        files={
            "file": (
                "other.docx",
                docx_bytes(),
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data=_valid_form(data.job.id),
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "IDEMPOTENCY_CONFLICT"

    # Different idempotency key but identical file SHA-256 deduplicates safely.
    sha_dup = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers | {"Idempotency-Key": "tally-sub-002"},
        files={"file": ("copy.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id),
    )
    assert sha_dup.status_code == 201
    assert sha_dup.json()["cv_file_id"] == str(cv_id)
    assert sha_dup.json()["deduplicated"] is True

    audits = list(
        db_session.scalars(select(AuditLog).where(AuditLog.action == "integration.cv_uploaded"))
    )
    assert len(audits) == 3
    for idx, entry in enumerate(audits):
        serialized = str(entry.details)
        assert secret_note not in serialized
        assert "applicant-realname" not in serialized
        assert "tally-sub" not in serialized
        assert set(entry.details) == {
            "has_job",
            "consent_version",
            "deduplicated",
            "consent_persisted",
        }
        assert entry.details["consent_persisted"] is (idx == 0)

    # Cross-job SHA-256 duplicate is rejected 409 instead of silently discarding new consent/job.
    cross_job = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers | {"Idempotency-Key": "tally-sub-003"},
        files={"file": ("copy.pdf", PDF, "application/pdf")},
        data=_valid_form(None),
    )
    assert cross_job.status_code == 409
    assert cross_job.json()["error"]["code"] == "DUPLICATE_CV"

    # Duplicate Idempotency-Key headers are rejected 422.
    dup_hdr = client.post(
        "/api/v1/integrations/cv-files",
        headers=[*headers.items(), ("Idempotency-Key", "k1"), ("Idempotency-Key", "k2")],
        files={"file": ("other.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id),
    )
    assert dup_hdr.status_code == 422


def test_worker_propagates_form_consent_and_t29_purge_scrubs_intake_columns(
    client, db_session, account, intake_env, monkeypatch
):
    data, storage, settings, headers, _ = intake_env
    consent_at = (datetime.now(UTC) - timedelta(minutes=3)).replace(microsecond=0)
    res = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers | {"Idempotency-Key": "tally-consent-1"},
        files={"file": ("synthetic.pdf", PDF, "application/pdf")},
        data=_valid_form(
            data.job.id,
            consent_at=consent_at.isoformat(),
            consent_version="pdpl-v2",
            consent_note="Synthetic ticked checkbox",
            source_form="google-form",
        ),
    )
    assert res.status_code == 201, res.text
    cv_id = UUID(res.json()["cv_file_id"])

    @contextmanager
    def fake_worker_session():
        yield db_session

    monkeypatch.setattr(tasks, "worker_session", fake_worker_session)
    monkeypatch.setattr(tasks, "build_storage", lambda _s: storage)
    monkeypatch.setattr(tasks, "dispatch_score", Mock())
    monkeypatch.setattr(
        tasks,
        "extract_text",
        lambda *_a, **_k: ExtractResult(
            text=(
                "Họ tên: Ứng viên Form Giả\n"
                "Email: form-candidate@example.invalid\n"
                "Điện thoại: +84900000111\n"
                "Kỹ năng: Python, PostgreSQL. Kinh nghiệm 4 năm phát triển hệ thống backend."
            ),
            method=ExtractionMethod.pdf_text,
            page_count=1,
        ),
    )
    tasks.process_cv_file(str(cv_id))

    cv_row = db_session.get_one(CvFile, cv_id)
    assert cv_row.status == ProcessingStatus.done, (cv_row.processing_code, cv_row.error)
    assert cv_row.candidate_id is not None
    candidate = db_session.get_one(Candidate, cv_row.candidate_id)
    assert candidate.source == CandidateSource.form
    assert candidate.consent_at == consent_at
    assert candidate.consent_note == "[pdpl-v2] google-form: Synthetic ticked checkbox"

    now = datetime.now(UTC)
    freeze_candidate(db_session, candidate.id, now)
    purge_candidate(db_session, storage, candidate.id, actor_id=account.id, now=now)
    db_session.refresh(cv_row)
    assert cv_row.intake_consent_at is None
    assert cv_row.intake_consent_version is None
    assert cv_row.intake_consent_note is None
    assert cv_row.intake_source_form is None
    assert cv_row.intake_idempotency_hash is None


def test_erase_unlinked_file_scrubs_intake_columns_for_erased_contact(
    client, db_session, intake_env
):
    data, storage, _, headers, _ = intake_env
    res = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers | {"Idempotency-Key": "tally-erased-1"},
        files={"file": ("synthetic.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id),
    )
    assert res.status_code == 201
    cv_row = db_session.get_one(CvFile, UUID(res.json()["cv_file_id"]))
    record_erased_contacts(db_session, [data.candidate], datetime.now(UTC))
    erase_unlinked_file(db_session, storage, cv_row, datetime.now(UTC))
    db_session.commit()
    db_session.refresh(cv_row)
    assert cv_row.intake_consent_at is None
    assert cv_row.intake_consent_version is None
    assert cv_row.intake_consent_note is None
    assert cv_row.intake_source_form is None
    assert cv_row.intake_idempotency_hash is None


def test_form_intake_existing_candidate_requires_hr_identity_review(
    client, db_session, intake_env, monkeypatch
):
    """Unverified public form CV matching an existing contact must not forge consent or merge."""
    data, storage, _, headers, _ = intake_env
    data.candidate.full_name = "Ứng viên Gốc"
    data.candidate.email = "existing-victim@example.invalid"
    data.candidate.consent_at = None
    data.candidate.consent_note = None
    db_session.commit()

    res = client.post(
        "/api/v1/integrations/cv-files",
        headers=headers | {"Idempotency-Key": "tally-spoof-1"},
        files={"file": ("spoof.pdf", PDF, "application/pdf")},
        data=_valid_form(data.job.id, consent_version="spoof-v1", consent_note="forged consent"),
    )
    assert res.status_code == 201
    cv_id = UUID(res.json()["cv_file_id"])

    @contextmanager
    def fake_worker_session():
        yield db_session

    monkeypatch.setattr(tasks, "worker_session", fake_worker_session)
    monkeypatch.setattr(tasks, "build_storage", lambda _s: storage)
    monkeypatch.setattr(tasks, "dispatch_score", Mock())
    monkeypatch.setattr(
        tasks,
        "extract_text",
        lambda *_a, **_k: ExtractResult(
            text=(
                "Họ tên: Tên Giả Mạo\nEmail: existing-victim@example.invalid\nKỹ năng: Python, SQL."
            ),
            method=ExtractionMethod.pdf_text,
            page_count=1,
        ),
    )
    tasks.process_cv_file(str(cv_id))

    cv_row = db_session.get_one(CvFile, cv_id)
    assert cv_row.status == ProcessingStatus.failed
    assert cv_row.processing_code == "CV_IDENTITY_REVIEW_REQUIRED"
    assert cv_row.candidate_id is None
    db_session.refresh(data.candidate)
    assert data.candidate.full_name == "Ứng viên Gốc"
    assert data.candidate.consent_at is None
    assert data.candidate.consent_note is None
