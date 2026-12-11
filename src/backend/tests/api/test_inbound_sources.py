"""T49 integration tests: inbound channel persistence, cleaned matching, receipt guard, report."""

from datetime import UTC, date, datetime, timedelta
from email.message import EmailMessage as MIMEMessage

from sqlalchemy import select

from app.core.config import get_settings
from app.email import inbound
from app.models import Candidate, CvFile, InboundEmail
from app.models.enums import CandidateSource, JobStatus, ProcessingStatus
from app.models.users import UserRole
from app.services.privacy import freeze_candidate, purge_candidate
from app.storage import build_storage
from tests.api.test_cv_pipeline import cv_docx
from tests.api.test_pipeline import seed_records
from tests.auth_helpers import sign_in


def _build_mail(
    *,
    sender: str,
    subject: str,
    message_id: str,
    received_at: str = "Thu, 10 Dec 2026 03:00:00 +0000",
    attachments: tuple[tuple[str, bytes], ...] = (),
) -> bytes:
    msg = MIMEMessage()
    msg["From"] = sender
    msg["Subject"] = subject
    msg["Message-ID"] = message_id
    msg["Date"] = received_at
    msg.set_content("Nội dung email giả T49.")
    for name, data in attachments:
        msg.add_attachment(data, maintype="application", subtype="octet-stream", filename=name)
    return msg.as_bytes()


def test_ingest_records_channel_cleans_subject_and_preserves_channel_after_purge(
    db_session, account, tmp_path
) -> None:
    records = seed_records(db_session, account)
    records.job.status = JobStatus.open
    records.job.title = "Kỹ sư Backend Python"
    db_session.commit()
    settings = get_settings().model_copy(
        update={"imap_enabled": True, "storage_local_dir": tmp_path / "intake"}
    )
    sample = cv_docx("Họ tên: Nhân Vật Kênh Giả\nEmail: kenht49@example.invalid\nKỹ năng: Python")
    raw_topcv = _build_mail(
        sender="TopCV <notify@mail.topcv.vn>",
        subject="Fwd: [TopCV] Kỹ sư Backend Python",
        message_id="<t49-topcv@example.invalid>",
        attachments=[("cv.docx", sample)],
    )
    raw_spoof = _build_mail(
        sender="Fake <notify@topcv.vn.evil.invalid>",
        subject="Không khớp Job",
        message_id="<t49-spoof@example.invalid>",
        attachments=(),
    )
    raw_long_spoof = _build_mail(
        sender=("a" * 245) + "@topcv.vn.evil.invalid",
        subject="Không khớp Job",
        message_id="<t49-long-spoof@example.invalid>",
        attachments=(),
    )
    inbound.ingest_message(db_session, raw_topcv, settings)
    inbound.ingest_message(db_session, raw_spoof, settings)
    inbound.ingest_message(db_session, raw_long_spoof, settings)

    rows = {
        row.message_id: row
        for row in db_session.scalars(select(InboundEmail)).all()
        if row.message_id
    }
    assert rows["<t49-topcv@example.invalid>"].channel == "topcv"
    assert rows["<t49-topcv@example.invalid>"].status == "processed"
    assert rows["<t49-spoof@example.invalid>"].channel == "direct_email"
    assert rows["<t49-spoof@example.invalid>"].status == "ignored"
    assert rows["<t49-long-spoof@example.invalid>"].channel == "direct_email"

    cv_file = db_session.scalar(select(CvFile))
    assert cv_file is not None
    assert cv_file.job_id == records.job.id

    # Link candidate and run T29 purge: PII wiped while non-PII categorical channel remains valid.
    cv_file.candidate_id = records.candidate.id
    db_session.commit()
    now = datetime.now(UTC)
    freeze_candidate(db_session, records.candidate.id, now=now)
    purge_candidate(
        db_session, build_storage(settings), records.candidate.id, actor_id=None, now=now
    )
    purged_row = db_session.get_one(InboundEmail, rows["<t49-topcv@example.invalid>"].id)
    assert purged_row.from_email is None
    assert purged_row.subject is None
    assert purged_row.channel == "topcv"


def test_queue_receipt_and_recovery_skip_noreply_recipient(
    db_session, account, email_outbox, tmp_path, monkeypatch
) -> None:
    seed_records(db_session, account)
    noreply_candidate = Candidate(
        full_name="Ứng viên giả noreply",
        email="no-reply@mail.topcv.vn",
        retention_until=date(2099, 1, 1),
    )
    db_session.add(noreply_candidate)
    db_session.flush()
    cv_file = CvFile(
        candidate_id=noreply_candidate.id,
        source=CandidateSource.email,
        status=ProcessingStatus.done,
        storage_key="synthetic-t49-key",
        original_filename="cv.docx",
        sha256="a" * 64,
        mime_type="application/octet-stream",
        size_bytes=12,
    )
    db_session.add(cv_file)
    db_session.commit()
    settings = get_settings().model_copy(
        update={"imap_enabled": True, "storage_local_dir": tmp_path}
    )
    inbound.queue_receipt(db_session, cv_file.id, settings)
    assert email_outbox == []

    queued_ids: list = []
    monkeypatch.setattr(
        inbound, "queue_receipt", lambda _session, file_id, _cfg: queued_ids.append(file_id)
    )
    inbound.recover_intake(db_session, settings)
    assert queued_ids == []


def test_sources_report_aggregates_by_channel_and_enforces_manager_role(
    client, db_session, account
) -> None:
    seed_records(db_session, account)
    in_period = datetime(2026, 12, 10, 4, 0, tzinfo=UTC)
    out_of_period = datetime(2026, 11, 1, 4, 0, tzinfo=UTC)
    db_session.add_all(
        [
            InboundEmail(
                message_id="<s1@example.invalid>",
                received_at=in_period,
                processed_at=in_period,
                attachment_count=1,
                status="processed",
                channel="topcv",
            ),
            InboundEmail(
                message_id="<s2@example.invalid>",
                received_at=in_period,
                processed_at=in_period,
                attachment_count=1,
                status="processed",
                channel="topcv",
            ),
            InboundEmail(
                message_id="<s3@example.invalid>",
                received_at=in_period,
                processed_at=in_period,
                attachment_count=1,
                status="processed",
                channel="linkedin",
            ),
            InboundEmail(
                message_id="<s4@example.invalid>",
                received_at=in_period,
                processed_at=in_period,
                attachment_count=0,
                status="ignored",
                channel="direct_email",
            ),
            InboundEmail(
                message_id="<s5@example.invalid>",
                received_at=in_period,
                processed_at=in_period,
                attachment_count=1,
                status="processed",
                channel="itviec",
                deleted_at=in_period + timedelta(minutes=5),
            ),
            InboundEmail(
                message_id="<s6@example.invalid>",
                received_at=out_of_period,
                processed_at=out_of_period,
                attachment_count=1,
                status="processed",
                channel="glints",
            ),
        ]
    )
    account.role = UserRole.lead
    db_session.commit()
    sign_in(client)

    res = client.get("/api/v1/reports/sources", params={"from": "2026-12-09", "to": "2026-12-11"})
    assert res.status_code == 200, res.text
    assert res.headers.get("cache-control") == "no-store"
    body = res.json()
    assert body["period"]["definition_status"] == "draft"
    assert body["total_processed"] == 3
    assert body["total_ignored"] == 1
    by_channel = {item["channel"]: item for item in body["items"]}
    assert set(by_channel) == {
        "topcv",
        "vietnamworks",
        "linkedin",
        "itviec",
        "careerviet",
        "glints",
        "direct_email",
    }
    assert by_channel["topcv"] == {
        "channel": "topcv",
        "processed": 2,
        "ignored": 0,
        "share": 0.6667,
    }
    assert by_channel["linkedin"] == {
        "channel": "linkedin",
        "processed": 1,
        "ignored": 0,
        "share": 0.3333,
    }
    assert by_channel["direct_email"] == {
        "channel": "direct_email",
        "processed": 0,
        "ignored": 1,
        "share": 0.0,
    }
    assert by_channel["itviec"]["processed"] == 0
    assert by_channel["glints"]["processed"] == 0

    # Unsupported recruiter_id filter must be rejected explicitly (422), never silently ignored.
    bad = client.get(
        "/api/v1/reports/sources",
        params={"from": "2026-12-09", "to": "2026-12-11", "recruiter_id": str(account.id)},
    )
    assert bad.status_code == 422

    # Recruiter is denied mailbox-wide channel stats.
    account.role = UserRole.recruiter
    db_session.commit()
    denied = client.get(
        "/api/v1/reports/sources", params={"from": "2026-12-09", "to": "2026-12-11"}
    )
    assert denied.status_code == 403

    # Admin allowed; job_id/hiring_unit_id rejected; 17:00 UTC falls on the next Vietnam day.
    boundary_ts = datetime(2026, 12, 12, 17, 0, tzinfo=UTC)  # 2026-12-13 00:00+07:00
    db_session.add(
        InboundEmail(
            message_id="<s-boundary@example.invalid>",
            received_at=boundary_ts,
            processed_at=boundary_ts,
            attachment_count=1,
            status="processed",
            channel="vietnamworks",
        )
    )
    account.role = UserRole.admin
    db_session.commit()
    for extra_key in ("job_id", "hiring_unit_id"):
        rejected = client.get(
            "/api/v1/reports/sources",
            params={"from": "2026-12-12", "to": "2026-12-13", extra_key: str(account.id)},
        )
        assert rejected.status_code == 422
    before = client.get(
        "/api/v1/reports/sources", params={"from": "2026-12-12", "to": "2026-12-13"}
    )
    assert before.status_code == 200 and before.json()["total_processed"] == 0
    after = client.get("/api/v1/reports/sources", params={"from": "2026-12-13", "to": "2026-12-14"})
    assert after.status_code == 200 and after.json()["total_processed"] == 1


def test_purge_erases_mixed_case_ignored_inbound_sender(db_session, account, tmp_path) -> None:
    records = seed_records(db_session, account)
    records.candidate.email = "mixed-case@example.invalid"
    now = datetime.now(UTC)
    ignored = InboundEmail(
        message_id="<mixed-case@example.invalid>",
        from_email="Mixed-Case@EXAMPLE.INVALID",
        subject="Chủ đề giả",
        received_at=now,
        processed_at=now,
        attachment_count=0,
        status="ignored",
        channel="direct_email",
    )
    db_session.add(ignored)
    db_session.commit()
    settings = get_settings().model_copy(update={"storage_local_dir": tmp_path})
    freeze_candidate(db_session, records.candidate.id, now=now)
    purge_candidate(
        db_session, build_storage(settings), records.candidate.id, actor_id=None, now=now
    )
    db_session.refresh(ignored)
    assert ignored.from_email is None
    assert ignored.subject is None
    assert ignored.channel == "direct_email"
