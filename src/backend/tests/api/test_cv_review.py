"""T44: synthetic DOCX → real storage/DB/worker → explicit human review."""

import hashlib
from contextlib import contextmanager
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import uuid4

import pytest
from hr_ats_ai.llm import FakeLLM
from sqlalchemy import func, select

from app.models import Application, AuditLog, Candidate, CvFile, Job, JobMember, UserRole
from app.models.enums import CandidateSource, ProcessingStatus
from app.services.privacy import freeze_candidate
from app.storage import LocalStorage
from app.workers import tasks
from tests.api.test_cv_pipeline import cv_docx
from tests.api.test_pipeline import seed_records
from tests.auth_helpers import csrf_headers, sign_in

MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
TEXT = (
    "Họ tên: Nhân vật duyệt giả\nChức danh: Lập trình viên\nKỹ năng: Python, SQL\n"
    "Kinh nghiệm: Phát triển dịch vụ mô phỏng\n"
)
CLAIM = "Email: replacement-review@example.invalid\nEmail: existing-review@example.invalid\n"


@pytest.fixture
def review_runtime(db_session, account, tmp_path, monkeypatch):
    storage = LocalStorage(tmp_path / "cv-review")
    records = seed_records(db_session, account)
    calls = []

    class RecordingFake(FakeLLM):
        def complete_json(self, **kwargs):
            calls.append(kwargs)
            return super().complete_json(**kwargs)

    @contextmanager
    def worker_session():
        yield db_session

    monkeypatch.setattr(tasks, "worker_session", worker_session)
    monkeypatch.setattr(tasks, "build_storage", lambda settings: storage)
    monkeypatch.setattr(tasks, "get_llm_client", lambda settings: RecordingFake())
    count = 0

    def make_file(
        text=TEXT,
        *,
        code="CV_PROCESSING_FAILED",
        source=CandidateSource.upload,
        pending=False,
        job_id=True,
        uploader=None,
    ):
        nonlocal count
        count += 1
        text += f"\nMẫu số: {count}"
        data = cv_docx(text)
        row = CvFile(
            source=source,
            storage_key=storage.put(data, MIME),
            original_filename=f"review-{count}.docx",
            mime_type=MIME,
            size_bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            job_id=records.job.id if job_id is True else job_id,
            uploaded_by=uploader or account.id,
            status=ProcessingStatus.pending if pending else ProcessingStatus.failed,
            extracted_text=None if pending else text,
            processing_code=None if pending else code,
            error=None if pending else "SYNTHETIC_PRIVATE_ERROR_DO_NOT_EXPOSE",
        )
        db_session.add(row)
        db_session.commit()
        return row

    return SimpleNamespace(storage=storage, records=records, make_file=make_file, calls=calls)


def submit(client, file, **overrides):
    return client.post(
        f"/api/v1/cv-review/{file.id}/retry",
        headers=csrf_headers(client),
        json={"expected_revision": file.review_revision, **overrides},
    )


def test_email_claim_requires_explicit_authorized_identity_review(
    client, db_session, account, review_runtime
):
    runtime = review_runtime
    person = runtime.records.candidate
    person.email = "existing-review@example.invalid"
    db_session.commit()
    file = runtime.make_file(TEXT + CLAIM, source=CandidateSource.email, pending=True)
    original_key, original_hash = file.storage_key, file.sha256
    tasks.process_cv_file.run(str(file.id))
    assert (
        file.status == ProcessingStatus.failed
        and file.processing_code == "CV_IDENTITY_REVIEW_REQUIRED"
    )
    assert file.extracted_text and file.candidate_id is None and file.parsed_json is None
    assert person.email == "existing-review@example.invalid"
    sign_in(client)
    listing = client.get("/api/v1/cv-review")
    assert listing.status_code == 200 and listing.json()["total"] == 1
    assert listing.json()["items"][0]["reason"] == "identity"
    assert "replacement-review" not in listing.text and "PRIVATE_ERROR" not in listing.text
    detail = client.get(f"/api/v1/cv-review/{file.id}")
    assert detail.status_code == 200 and detail.json()["identity_match"]["id"] == str(person.id)
    assert submit(client, file).status_code == 409
    before_apps = db_session.scalar(select(func.count()).select_from(Application))
    response = submit(client, file, confirm_identity=True, candidate_id=str(person.id))
    assert response.status_code == 202, response.text
    assert file.status == ProcessingStatus.done and file.candidate_id == person.id
    assert file.source == CandidateSource.email and file.storage_key == original_key
    assert (
        file.sha256 == original_hash
        and file.reviewed_by == account.id
        and file.review_revision == 1
    )
    assert person.email == "replacement-review@example.invalid" and person.consent_at is None
    assert db_session.scalar(select(func.count()).select_from(Application)) == before_apps
    assert client.get("/api/v1/cv-review").json()["total"] == 0
    saved = person.updated_at
    tasks.process_cv_file.run(str(file.id))
    assert person.updated_at == saved
    stale = submit(
        client, file, expected_revision=0, confirm_identity=True, candidate_id=str(person.id)
    )
    assert stale.status_code == 409
    for audit in db_session.scalars(select(AuditLog).where(AuditLog.entity_id == file.id)):
        assert "replacement-review" not in str(audit.details)
        assert TEXT not in str(audit.details)


def test_correction_still_requires_privacy_guard_and_preserves_original(
    client, db_session, account, review_runtime
):
    runtime = review_runtime
    private = "Passport: SYNTHETIC_PRIVATE_MARKER"
    file = runtime.make_file(TEXT + private, pending=True)
    original = runtime.storage.get(file.storage_key)
    digest = file.sha256
    tasks.process_cv_file.run(str(file.id))
    assert (
        file.status == ProcessingStatus.failed
        and file.processing_code == "CV_PRIVACY_REVIEW_REQUIRED"
    )
    assert runtime.calls == []
    sign_in(client)
    assert submit(client, file, text=TEXT + private).status_code == 202
    assert file.status == ProcessingStatus.failed and runtime.calls == []
    assert submit(client, file, text=TEXT).status_code == 202
    assert file.status == ProcessingStatus.done and file.review_revision == 2
    assert file.sha256 == digest and runtime.storage.get(file.storage_key) == original
    assert "SYNTHETIC_PRIVATE_MARKER" in file.extracted_text
    assert all("SYNTHETIC_PRIVATE_MARKER" not in call["user"] for call in runtime.calls)
    assert all("Nhân vật duyệt giả" not in call["user"] for call in runtime.calls)


@pytest.mark.parametrize(
    "scope", ["admin", "lead", "owner", "member", "outsider", "private", "private_other"]
)
def test_queue_permissions_are_applied_to_list_detail_and_retry(
    client, db_session, account, review_runtime, monkeypatch, scope
):
    runtime = review_runtime
    if scope == "lead":
        account.role = UserRole.lead
    elif scope != "admin":
        account.role = UserRole.recruiter
    if scope in {"member", "outsider"}:
        runtime.records.job.owner_id = runtime.records.other.id
    if scope == "member":
        db_session.add(JobMember(job_id=runtime.records.job.id, user_id=account.id))
    db_session.commit()
    file = runtime.make_file(
        job_id=None if scope.startswith("private") else True,
        uploader=runtime.records.other.id if scope == "private_other" else None,
    )
    monkeypatch.setattr(tasks.process_cv_file, "delay", Mock())
    sign_in(client)
    allowed = scope not in {"outsider", "private_other"}
    assert client.get("/api/v1/cv-review").json()["total"] == int(allowed)
    detail = client.get(f"/api/v1/cv-review/{file.id}")
    assert detail.status_code == (200 if allowed else 403)
    assert submit(client, file).status_code == (202 if allowed else 403)


@pytest.mark.parametrize("revocation", ["inactive", "job_access", "target_access"])
def test_worker_rechecks_reviewer_authority_before_updating_identity(
    client, db_session, account, review_runtime, monkeypatch, revocation
):
    runtime = review_runtime
    runtime.records.candidate.email = "existing-review@example.invalid"
    db_session.commit()
    file = runtime.make_file(TEXT + CLAIM, source=CandidateSource.email)
    monkeypatch.setattr(tasks.process_cv_file, "delay", Mock())
    sign_in(client)
    assert (
        submit(
            client, file, confirm_identity=True, candidate_id=str(runtime.records.candidate.id)
        ).status_code
        == 202
    )
    if revocation == "inactive":
        account.is_active = False
    else:
        account.role = UserRole.recruiter
        if revocation == "job_access":
            runtime.records.job.owner_id = runtime.records.other.id
        else:
            foreign = Job(
                title="Job ngoài phạm vi giả",
                description="Mô tả mô phỏng",
                owner_id=runtime.records.other.id,
                hiring_unit_id=runtime.records.job.hiring_unit_id,
            )
            db_session.add(foreign)
            db_session.flush()
            runtime.records.application.job_id = foreign.id
    db_session.commit()
    tasks.process_cv_file.run(str(file.id))
    assert file.status == ProcessingStatus.failed and file.processing_code == "CV_REVIEW_FORBIDDEN"
    assert runtime.records.candidate.email == "existing-review@example.invalid"
    assert file.candidate_id is None


def test_editing_contacts_cannot_change_the_confirmed_target(
    client, db_session, account, review_runtime
):
    runtime = review_runtime
    runtime.records.candidate.email = "existing-review@example.invalid"
    db_session.commit()
    file = runtime.make_file(TEXT)
    sign_in(client)
    checked = client.post(
        f"/api/v1/cv-review/{file.id}/identity-check",
        headers=csrf_headers(client),
        json={"text": TEXT + CLAIM},
    )
    assert checked.status_code == 200
    assert checked.json()["identity_match"]["id"] == str(runtime.records.candidate.id)
    rejected = submit(
        client, file, text=TEXT + CLAIM, candidate_id=str(uuid4()), confirm_identity=True
    )
    assert rejected.status_code == 409 and file.status == ProcessingStatus.failed


def test_original_contacts_still_block_recreation_after_erasure(
    client, db_session, account, review_runtime, monkeypatch
):
    runtime = review_runtime
    person = runtime.records.candidate
    person.email = "existing-review@example.invalid"
    db_session.commit()
    file = runtime.make_file(TEXT + CLAIM)
    monkeypatch.setattr(tasks.process_cv_file, "delay", Mock())
    sign_in(client)
    # The corrected input has no contact; the original intake must still honor erasure.
    assert submit(client, file, text=TEXT).status_code == 202
    freeze_candidate(db_session, person.id, datetime.now(UTC))
    tasks.process_cv_file.run(str(file.id))
    assert file.deleted_at is not None and file.storage_key is None
    assert file.review_text is None and file.extracted_text is None
    assert db_session.scalar(select(func.count()).select_from(Candidate)) == 1


def test_dispatch_failure_is_safe_and_retry_preserves_corrected_text(
    client, db_session, account, review_runtime, monkeypatch, caplog
):
    file = review_runtime.make_file(TEXT)
    monkeypatch.setattr(
        tasks.process_cv_file, "delay", Mock(side_effect=RuntimeError("SYNTHETIC_SECRET"))
    )
    sign_in(client)
    first = submit(client, file, text=TEXT + "\nNgôn ngữ: English")
    assert first.status_code == 202 and file.processing_code == "CV_QUEUE_UNAVAILABLE"
    corrected = file.review_text
    monkeypatch.setattr(tasks.process_cv_file, "delay", Mock())
    assert submit(client, file).status_code == 202
    assert file.review_text == corrected and file.status == ProcessingStatus.pending
    assert "SYNTHETIC_SECRET" not in caplog.text and TEXT not in caplog.text


def test_candidate_read_access_does_not_allow_review_for_a_foreign_job(
    client, db_session, account, review_runtime
):
    runtime = review_runtime
    account.role = UserRole.recruiter
    foreign = Job(
        title="Job ngoài phạm vi giả",
        description="Mô tả mô phỏng",
        owner_id=runtime.records.other.id,
        hiring_unit_id=runtime.records.job.hiring_unit_id,
    )
    db_session.add(foreign)
    db_session.commit()
    file = runtime.make_file(job_id=foreign.id)
    file.candidate_id = runtime.records.candidate.id
    db_session.commit()
    sign_in(client)
    assert client.get("/api/v1/cv-review").json()["total"] == 0
    assert client.get(f"/api/v1/cv-review/{file.id}").status_code == 403
    assert submit(client, file).status_code == 403


def test_calendar_service_token_cannot_open_the_review_queue(
    client, db_session, account, review_runtime
):
    from tests.api.test_integration_tokens import service_headers

    _, headers = service_headers(db_session, account, ["calendar:sync"])
    client.cookies.clear()
    assert client.get("/api/v1/cv-review", headers=headers).status_code == 401
