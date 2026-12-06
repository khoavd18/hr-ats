"""Seed only synthetic review scenarios for the browser acceptance tests."""

import hashlib
from datetime import UTC, date, datetime, timedelta
from io import BytesIO
from pathlib import Path
from uuid import uuid4

from docx import Document


def seed_upgrade(session, directory, calendar):
    from app.core.security import hash_password
    from app.models import Application, Candidate, CvFile, HiringUnit, Job, User, WebhookEndpoint
    from app.models.enums import ApplicationStage, CandidateSource, HiringUnitKind, ProcessingStatus
    from app.models.users import UserRole
    from app.services.integration_events import PATHS
    from app.services.integration_tokens import issue_token
    from app.storage import LocalStorage
    from app.workers.tasks import process_cv_file

    user = User(
        email="browser-upgrade@example.invalid",
        full_name="HR thử gói nâng cấp giả",
        role=UserRole.admin,
        password_hash=hash_password("synthetic-browser-password"),
    )
    unit = HiringUnit(name="Phòng ban thử nghiệm giả", kind=HiringUnitKind.department)
    person = Candidate(
        full_name="Ứng viên đối chiếu giả",
        email="existing-upgrade@example.invalid",
        retention_until=date(2099, 1, 1),
    )
    session.add_all([user, unit, person])
    session.flush()
    job = Job(
        title="Gói nâng cấp thử nghiệm",
        description="Tuyển lập trình viên cho dữ liệu giả",
        owner_id=user.id,
        hiring_unit_id=unit.id,
        status="open",
        must_have=["Python"],
        nice_to_have=["SQL"],
    )
    session.add(job)
    session.flush()
    application = Application(
        candidate_id=person.id, job_id=job.id, owner_id=user.id, stage=ApplicationStage.submitted
    )
    session.add(application)
    session.add(WebhookEndpoint(id=uuid4(), path=PATHS["calendar"], enabled=True))
    _, token = issue_token(
        session, user.id, ["calendar:sync"], datetime.now(UTC) + timedelta(days=1)
    )
    calendar.configure(token)
    storage = LocalStorage(Path(directory))
    files = []
    for name, text, source in (
        (
            "upgrade-identity.docx",
            "Họ tên: Nhân vật đối chiếu giả\nEmail: replacement-upgrade@example.invalid\n"
            "Email: existing-upgrade@example.invalid",
            CandidateSource.email,
        ),
        (
            "upgrade-privacy.docx",
            "Họ tên: Nhân vật riêng tư giả\nEmail: private-upgrade@example.invalid\n"
            "Passport: SYNTHETIC_PRIVATE_MARKER",
            CandidateSource.upload,
        ),
    ):
        text += (
            "\nChức danh: Lập trình viên\nKỹ năng: Python, SQL\n"
            "Kinh nghiệm: Phát triển dịch vụ mô phỏng và kiểm thử phần mềm.\n" * 3
        )
        document = Document()
        document.core_properties.author = "Synthetic T41 T44 fixture"
        for line in text.splitlines():
            document.add_paragraph(line)
        stream = BytesIO()
        document.save(stream)
        data = stream.getvalue()
        mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        file = CvFile(
            storage_key=storage.put(data, mime),
            original_filename=name,
            mime_type=mime,
            size_bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            source=source,
            uploaded_by=user.id,
            job_id=job.id,
            status=ProcessingStatus.pending,
        )
        session.add(file)
        files.append(file)
    session.commit()
    for file in files:
        process_cv_file.run(str(file.id))
    return {
        "application_id": application.id,
        "job_id": job.id,
        "identity_file_id": files[0].id,
        "privacy_file_id": files[1].id,
    }
