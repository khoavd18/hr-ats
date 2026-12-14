"""Spec 07 × every business endpoint, using persisted scope and real auth/DB.

Cases are an independent policy inventory, not generated from authorize().
The OpenAPI inventory test requires new endpoints to receive an explicit case.
"""

from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from unittest.mock import Mock
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.api.cv_files import storage_dependency
from app.core import security
from app.core.config import get_settings
from app.models import (
    Activity,
    Application,
    AuditLog,
    Candidate,
    CvFile,
    DataRequest,
    EmailMessage,
    EmailTemplate,
    IntegrationEvent,
    Interview,
    JobMember,
    JobPublication,
    Offer,
    Placement,
    ReportDelivery,
    ReportDraft,
    StageEvent,
    Task,
    User,
    UserSession,
    WebhookEndpoint,
    ZaloMessage,
    ZaloTemplate,
)
from app.models.enums import ActivityType, ApplicationStage, JobStatus, ProcessingStatus
from app.models.users import UserRole
from app.services.integration_tokens import SERVICE_SCOPES, issue_token
from app.storage import LocalStorage
from app.workers import email, reports, tasks
from app.workers import zalo as zalo_worker
from app.workers.integration_webhooks import deliver_integration_webhooks
from tests.api.test_pipeline import seed_records
from tests.auth_helpers import csrf_headers
from tests.cv_helpers import PDF


@dataclass(frozen=True)
class Case:
    name: str
    method: str
    path: str
    policy: str = "job"
    body: dict | None = None
    params: dict = field(default_factory=dict)
    status: int = 200


REPORT_PERIOD = {"from": "2026-11-01", "to": "2026-11-11"}
CASES = [
    Case("config", "GET", "/config/public", "all"),
    Case("jobs-list", "GET", "/jobs", "all"),
    Case("jobs-options", "GET", "/jobs/options", "all"),
    Case("job-detail", "GET", "/jobs/{job_id}"),
    Case(
        "job-create-self",
        "POST",
        "/jobs",
        "all",
        {
            "title": "Job mới giả",
            "hiring_unit_id": "$unit_id",
            "owner_id": "$actor_id",
        },
        status=201,
    ),
    Case(
        "job-create-other",
        "POST",
        "/jobs",
        "manager",
        {
            "title": "Job mới giả",
            "hiring_unit_id": "$unit_id",
            "owner_id": "$other_id",
        },
        status=201,
    ),
    Case("job-edit", "PATCH", "/jobs/{job_id}", body={"title": "Tiêu đề mới giả"}),
    Case("job-clone", "POST", "/jobs/{job_id}/clone", status=201),
    Case("job-owner", "PATCH", "/jobs/{job_id}", "manager", {"owner_id": "$new_owner_id"}),
    Case("job-members", "PUT", "/jobs/{job_id}/members", body={"user_ids": []}),
    Case("ranking", "GET", "/jobs/{job_id}/applications"),
    Case(
        "bulk-move",
        "POST",
        "/jobs/{job_id}/applications/bulk-move",
        body={"application_ids": ["$application_id"], "to_stage": "interview"},
    ),
    Case(
        "bulk-undo",
        "POST",
        "/jobs/{job_id}/applications/bulk-undo",
        body={"application_ids": ["$application_id"]},
    ),
    Case(
        "bulk-email-preview",
        "POST",
        "/jobs/{job_id}/emails/bulk-preview",
        body={"application_ids": ["$application_id"], "template_id": "$template_id"},
    ),
    Case(
        "bulk-email-send",
        "POST",
        "/jobs/{job_id}/emails/bulk-send",
        body={
            "application_ids": ["$application_id"],
            "template_id": "$template_id",
            "confirmed": True,
        },
        status=202,
    ),
    Case("export-candidates", "GET", "/jobs/{job_id}/export.xlsx"),
    Case("pipeline", "GET", "/jobs/{job_id}/pipeline"),
    Case("suggestions", "GET", "/jobs/{job_id}/suggestions"),
    Case("rescore-job", "POST", "/jobs/{job_id}/rescore", status=202),
    Case(
        "application-create",
        "POST",
        "/applications",
        body={
            "candidate_id": "$free_id",
            "job_id": "$job_id",
        },
        status=201,
    ),
    Case("application-detail", "GET", "/applications/{application_id}"),
    Case("application-rescore", "POST", "/applications/{application_id}/rescore", status=202),
    Case("move", "POST", "/applications/{application_id}/move", body={"to_stage": "screening"}),
    Case("undo", "POST", "/applications/{application_id}/undo"),
    Case(
        "feedback", "POST", "/applications/{application_id}/ai-feedback", body={"verdict": "agree"}
    ),
    Case(
        "note",
        "POST",
        "/applications/{application_id}/notes",
        body={"text": "Ghi chú giả"},
        status=201,
    ),
    Case(
        "candidate-edit", "PATCH", "/candidates/{candidate_id}", body={"full_name": "Tên mới giả"}
    ),
    Case("bank-search", "GET", "/candidates", "all"),
    Case("bank-semantic", "GET", "/candidates/search/semantic", "all", params={"q": "Python"}),
    Case(
        "bank-merge", "POST", "/candidates/{free_id}/merge", "manager", {"into_id": "$candidate_id"}
    ),
    Case("upload-job", "POST", "/cv-files"),
    Case("upload-bank", "POST", "/cv-files", "all"),
    Case("cv-status", "GET", "/cv-files/{cv_file_id}"),
    Case("cv-download", "GET", "/cv-files/{cv_file_id}/download"),
    Case("cv-review-list", "GET", "/cv-review", "all"),
    Case("cv-review-detail", "GET", "/cv-review/{file_id}"),
    Case(
        "cv-review-check",
        "POST",
        "/cv-review/{file_id}/identity-check",
        body={"text": "Kỹ năng: Python"},
    ),
    Case(
        "cv-review-retry",
        "POST",
        "/cv-review/{file_id}/retry",
        body={"expected_revision": 0},
        status=202,
    ),
    Case("calendar-status", "GET", "/interviews/{interview_id}/calendar"),
    Case("calendar-retry", "POST", "/interviews/{interview_id}/calendar/retry"),
    Case("units-list", "GET", "/hiring-units", "manager"),
    Case(
        "unit-create",
        "POST",
        "/hiring-units",
        "manager",
        {"name": "Đơn vị giả", "kind": "department"},
        status=201,
    ),
    Case("unit-edit", "PATCH", "/hiring-units/{unit_id}", "manager", {"name": "Tên mới giả"}),
    Case("templates-list", "GET", "/email-templates", "manager"),
    Case("template-options", "GET", "/email-templates/preview-options", "manager"),
    Case(
        "template-create",
        "POST",
        "/email-templates",
        "manager",
        {
            "key": "matrix_new",
            "name": "Mẫu giả",
            "subject": "Tiêu đề giả",
            "body": "Nội dung giả",
        },
        status=201,
    ),
    Case(
        "template-edit",
        "PATCH",
        "/email-templates/{template_id}",
        "manager",
        {"name": "Mẫu mới giả"},
    ),
    Case(
        "template-preview",
        "POST",
        "/email-templates/{template_id}/preview",
        "manager",
        {"application_id": "$application_id"},
    ),
    Case("mailbox", "GET", "/settings/mailbox", "manager"),
    Case("operations-status", "GET", "/settings/operations", "admin"),
    Case(
        "operations-connection-test",
        "POST",
        "/settings/operations/connections/{target}/test",
        "admin",
    ),
    Case("integration-settings", "GET", "/settings/integrations", "admin"),
    Case("integration-toggle", "PUT", "/settings/integrations/{kind}", "admin", {"enabled": True}),
    Case("integration-test", "POST", "/settings/integrations/{kind}/test", "admin", status=202),
    Case(
        "service-task", "POST", "/integrations/tasks", "service", {"title": "Việc giả"}, status=201
    ),
    Case(
        "service-summary", "GET", "/integrations/reports/summary", "service", params=REPORT_PERIOD
    ),
    Case("draft-list", "GET", "/report-drafts", "manager"),
    Case("draft-options", "GET", "/report-drafts/options", "manager"),
    Case("draft-create", "POST", "/report-drafts", "manager", {"kind": "daily"}, status=202),
    Case("draft-detail", "GET", "/report-drafts/{report_id}", "manager"),
    Case(
        "draft-edit",
        "PATCH",
        "/report-drafts/{report_id}",
        "manager",
        {"expected_revision": 1, "text": "Cần xem lại tiến độ trong kỳ."},
    ),
    Case(
        "draft-regenerate",
        "POST",
        "/report-drafts/{report_id}/regenerate",
        "manager",
        {"expected_revision": 1},
        status=202,
    ),
    Case(
        "draft-approve",
        "POST",
        "/report-drafts/{report_id}/approve",
        "manager",
        {"expected_revision": 1, "email_recipient_ids": ["$report_recipient_id"]},
    ),
    Case(
        "draft-retry",
        "POST",
        "/report-drafts/{report_id}/retry",
        "manager",
        {"delivery_id": "$report_delivery_id"},
    ),
    Case(
        "service-report-claim",
        "POST",
        "/integrations/reports/{report_id}/claim",
        "service",
        {"delivery_id": "$report_event_id", "revision": 1},
    ),
    Case(
        "service-report-receipt",
        "POST",
        "/integrations/reports/{report_id}/receipt",
        "service",
        {
            "delivery_id": "$report_event_id",
            "revision": 1,
            "outcome": "sent",
            "telegram_message_id": 123,
        },
    ),
    Case("service-cv", "POST", "/integrations/cv-files", "service", status=403),
    Case(
        "service-calendar-state",
        "GET",
        "/integrations/calendar/interviews/{interview_id}",
        "service",
    ),
    Case(
        "service-calendar-receipt",
        "POST",
        "/integrations/calendar/interviews/{interview_id}/receipt",
        "service",
        {
            "delivery_id": "$calendar_delivery_id",
            "revision": 1,
            "google_event_id": "$google_event_id",
        },
    ),
    Case("job-publications-list", "GET", "/jobs/{job_id}/publications", "manager"),
    Case("job-publish", "POST", "/jobs/{job_id}/publications/{channel}/publish", "manager"),
    Case("job-unpublish", "POST", "/jobs/{job_id}/publications/{channel}/unpublish", "manager"),
    Case(
        "service-pub-snapshot",
        "GET",
        "/integrations/publications/{job_id}/{channel}",
        "service",
    ),
    Case(
        "service-pub-receipt",
        "POST",
        "/integrations/publications/{job_id}/{channel}/receipt",
        "service",
        {
            "delivery_id": "$pub_delivery_id",
            "revision": 1,
            "status": "published",
            "external_id": "ext-matrix-1",
            "external_url": "https://boards.example.invalid/jobs/1",
        },
    ),
    Case("email-list", "GET", "/email-messages", params={"application_id": "$application_id"}),
    Case(
        "email-choices",
        "GET",
        "/email-messages/templates",
        params={"application_id": "$application_id"},
    ),
    Case(
        "email-preview",
        "POST",
        "/email-messages/preview",
        body={"application_id": "$application_id", "template_id": "$template_id"},
    ),
    Case(
        "email-create",
        "POST",
        "/email-messages",
        body={
            "application_id": "$application_id",
            "to_email": "matrix@example.invalid",
            "subject": "Thư giả",
            "body": "Nội dung giả",
        },
        status=201,
    ),
    Case("email-send", "POST", "/email-messages/{message_id}/send", status=202),
    Case("email-cancel", "POST", "/email-messages/{message_id}/cancel"),
    Case("zalo-templates-list", "GET", "/zalo/templates", "all"),
    Case(
        "zalo-template-create",
        "POST",
        "/zalo/templates",
        "manager",
        body={
            "template_id": "TPL_MATRIX_NEW",
            "name": "Mẫu Zalo giả mới",
            "purpose": "interview_invite",
            "param_keys": ["candidate_name"],
        },
        status=201,
    ),
    Case(
        "zalo-template-edit",
        "PATCH",
        "/zalo/templates/{zalo_template_id}",
        "manager",
        body={"name": "Mẫu Zalo sửa giả"},
    ),
    Case("zalo-messages-list", "GET", "/applications/{application_id}/zalo-messages"),
    Case(
        "zalo-message-create",
        "POST",
        "/applications/{application_id}/zalo-messages",
        body={
            "template_id": "$zalo_template_id",
            "to_phone": "0900000123",
            "template_data": {"candidate_name": "Ứng viên giả"},
        },
        status=201,
    ),
    Case("zalo-message-send", "POST", "/zalo/messages/{zalo_message_id}/send", status=202),
    Case("zalo-message-cancel", "POST", "/zalo/messages/{zalo_message_id}/cancel"),
    Case("users-list", "GET", "/users", "admin"),
    Case(
        "user-create",
        "POST",
        "/users",
        "admin",
        {
            "email": "matrix-new@example.invalid",
            "full_name": "Tài khoản mới giả",
            "password": "synthetic-matrix-password",
            "role": "recruiter",
        },
        status=201,
    ),
    Case("user-edit", "PATCH", "/users/{other_id}", "admin", {"role": "lead"}),
    Case(
        "user-reset-password",
        "POST",
        "/users/{other_id}/reset-password",
        "admin",
        {"new_password": "synthetic-admin-reset-password"},
        status=204,
    ),
    Case("retention", "GET", "/settings/retention", "admin"),
    Case("requests-list", "GET", "/data-requests", "admin"),
    Case(
        "request-create",
        "POST",
        "/data-requests",
        "admin",
        {"candidate_id": "$free_id", "requested_by_note": "Bằng chứng giả"},
        status=201,
    ),
    Case("request-execute", "POST", "/data-requests/{request_id}/execute", "admin"),
    Case("audit", "GET", "/audit-log", "admin"),
    Case(
        "consent",
        "POST",
        "/candidates/{candidate_id}/consent",
        body={"consent_at": "$consent_at", "note": "Bằng chứng giả"},
    ),
    Case(
        "extend",
        "POST",
        "/candidates/{candidate_id}/consent",
        "admin",
        {"consent_at": "$consent_at", "note": "Bằng chứng giả", "extend_retention": True},
    ),
    Case("interviews-list", "GET", "/interviews", "all", params={"mine": "false"}),
    Case(
        "interview-create",
        "POST",
        "/applications/{application_id}/interviews",
        body={"scheduled_at": "$scheduled_at"},
        status=201,
    ),
    Case("interview-edit", "PATCH", "/interviews/{interview_id}", body={"result": "pass"}),
    Case("interview-cancel", "POST", "/interviews/{interview_id}/cancel", status=204),
    Case("interview-ics", "GET", "/interviews/{interview_id}/ics"),
    Case("interview-scorecards-list", "GET", "/interviews/{interview_id}/scorecards"),
    Case(
        "interview-scorecard-upsert",
        "PUT",
        "/interviews/{interview_id}/scorecards/me",
        body={
            "recommendation": "yes",
            "overall_score": 4,
            "criteria_scores": [{"criterion": "Chuyên môn", "score": 4}],
        },
    ),
    Case("report-rejections", "GET", "/reports/rejections", "all", params=REPORT_PERIOD),
    Case(
        "report-rejections-export",
        "GET",
        "/reports/rejections/export.xlsx",
        "all",
        params=REPORT_PERIOD,
    ),
    Case(
        "report-other-rejections-export",
        "GET",
        "/reports/rejections/export.xlsx",
        "manager",
        params=REPORT_PERIOD | {"recruiter_id": "$other_id"},
    ),
    Case("report-sources", "GET", "/reports/sources", "manager", params=REPORT_PERIOD),
    Case(
        "report-sources-export",
        "GET",
        "/reports/sources/export.xlsx",
        "manager",
        params=REPORT_PERIOD,
    ),
    Case("report-hiring-units", "GET", "/reports/hiring-units", "all", params=REPORT_PERIOD),
    Case(
        "report-hiring-units-export",
        "GET",
        "/reports/hiring-units/export.xlsx",
        "all",
        params=REPORT_PERIOD,
    ),
    Case(
        "report-other-hiring-units-export",
        "GET",
        "/reports/hiring-units/export.xlsx",
        "manager",
        params=REPORT_PERIOD | {"recruiter_id": "$other_id"},
    ),
    Case(
        "offer-create",
        "POST",
        "/applications/{application_id}/offers",
        body={"status": "draft"},
        status=201,
    ),
    Case("offer-edit", "PATCH", "/offers/{offer_id}", body={"notes": "Ghi chú giả"}),
    Case(
        "placement-create",
        "POST",
        "/applications/{application_id}/placement",
        body={"start_date": "2026-11-15"},
        status=201,
    ),
    Case("placement-edit", "PATCH", "/placements/{placement_id}", body={"fee_amount": 0}),
    Case("placements-list", "GET", "/placements", "all", params={"mine": "false"}),
    Case("placements-export", "GET", "/placements/export.xlsx", "all", params={"mine": "false"}),
    Case("tasks-list", "GET", "/tasks", "all"),
    Case("tasks-team", "GET", "/tasks", "manager", params={"mine": "false"}),
    Case("task-options", "GET", "/tasks/application-options", params={"job_id": "$job_id"}),
    Case(
        "task-create",
        "POST",
        "/tasks",
        body={"title": "Việc giả", "application_id": "$application_id"},
        status=201,
    ),
    Case("task-edit", "PATCH", "/tasks/{task_id}", body={"status": "done"}),
    Case("overview", "GET", "/overview", "all"),
    Case("activities-list", "GET", "/activities", "all"),
    Case("activities-by-job", "GET", "/activities", "job", params={"job_id": "$job_id"}),
]
for report in ("summary", "funnel", "recruiters", "ai-agreement", "export.xlsx"):
    CASES.extend(
        [
            Case(f"report-{report}", "GET", f"/reports/{report}", "all", params=REPORT_PERIOD),
            Case(
                f"report-other-{report}",
                "GET",
                f"/reports/{report}",
                "manager",
                params=REPORT_PERIOD | {"recruiter_id": "$other_id"},
            ),
        ]
    )

SCOPES = [
    "admin",
    "lead",
    "owner",
    "member",
    "outsider",
    "revoked",
    "inactive",
    "anonymous",
    "integration",
]


def resolve(value, ids):
    if isinstance(value, dict):
        return {key: resolve(item, ids) for key, item in value.items()}
    if isinstance(value, list):
        return [resolve(item, ids) for item in value]
    return ids[value[1:]] if isinstance(value, str) and value.startswith("$") else value


@pytest.fixture
def matrix(app, client, db_session, account, tmp_path, monkeypatch, scope, case):
    account.role = {
        "admin": UserRole.admin,
        "lead": UserRole.lead,
        "integration": UserRole.admin,
    }.get(scope, UserRole.recruiter)
    db_session.flush()
    records = seed_records(db_session, account)
    records.job.owner_id = account.id if scope == "owner" else records.other.id
    records.candidate.email = "matrix@example.invalid"
    records.candidate.phone = "+84900000123"
    records.application.owner_id = (
        account.id
    )  # Owning an application alone must NOT grant Job access.
    records.application.stage = (
        ApplicationStage.offer if case.name == "placement-create" else ApplicationStage.submitted
    )
    if scope in {"member", "revoked"}:
        membership = JobMember(job_id=records.job.id, user_id=account.id)
        db_session.add(membership)
        db_session.flush()
        if scope == "revoked":
            db_session.delete(membership)
    free = Candidate(full_name="Ứng viên tự do giả", retention_until=date(2099, 1, 1))
    erased = Candidate(full_name="Ứng viên xoá giả", retention_until=date(2099, 1, 1))
    db_session.add_all([free, erased])
    db_session.flush()
    storage = LocalStorage(tmp_path / "matrix")
    app.dependency_overrides[storage_dependency] = lambda: storage
    settings = get_settings().model_copy(update={"storage_local_dir": storage.root})
    if case.name == "integration-test":
        settings.integration_webhooks_enabled = True
        db_session.add(WebhookEndpoint(id=uuid4(), path="/webhook/hr-ats/overdue", enabled=True))
        monkeypatch.setattr(deliver_integration_webhooks, "delay", Mock())
    if case.name.startswith(("calendar-", "service-calendar")):
        settings.integration_webhooks_enabled = True
        monkeypatch.setattr(get_settings(), "integration_webhooks_enabled", True)
        db_session.add(WebhookEndpoint(id=uuid4(), path="/webhook/hr-ats/calendar", enabled=True))
    if case.name.startswith("service-report-"):
        settings.integration_webhooks_enabled = True
        monkeypatch.setattr(get_settings(), "integration_webhooks_enabled", True)
        db_session.add(
            WebhookEndpoint(id=uuid4(), path="/webhook/hr-ats/daily-report", enabled=True)
        )
    if case.name.startswith(("job-pub", "job-unpub", "service-pub-")):
        settings.integration_webhooks_enabled = True
        monkeypatch.setattr(get_settings(), "integration_webhooks_enabled", True)
        records.job.status = JobStatus.open
        db_session.add(
            WebhookEndpoint(id=uuid4(), path="/webhook/hr-ats/job-publishing", enabled=True)
        )
        monkeypatch.setattr(deliver_integration_webhooks, "delay", Mock())
    if case.name == "zalo-message-send":
        settings.zalo_zns_enabled = True
        monkeypatch.setattr(get_settings(), "zalo_zns_enabled", True)
    if case.name.startswith("zalo-message-"):
        records.candidate.consent_at = datetime.now(UTC) - timedelta(minutes=5)
    app.dependency_overrides[get_settings] = lambda: settings
    cv_file = CvFile(
        candidate_id=records.candidate.id,
        job_id=records.job.id,
        uploaded_by=account.id,
        original_filename="synthetic.pdf",
        storage_key=storage.put(PDF, "application/pdf"),
        sha256=uuid4().hex,
        mime_type="application/pdf",
        size_bytes=len(PDF),
        status=ProcessingStatus.failed
        if case.name.startswith("cv-review-")
        else ProcessingStatus.done,
        processing_code="CV_PROCESSING_FAILED" if case.name.startswith("cv-review-") else None,
        extracted_text="Chức danh: Lập trình viên giả\nKỹ năng: Python",
    )
    template = EmailTemplate(
        key="matrix", name="Mẫu giả", subject="Thư giả", body="Chào {{ candidate_name }}"
    )
    interview = Interview(
        application_id=records.application.id,
        round=1,
        scheduled_at=datetime.now(UTC) + timedelta(days=1),
        duration_minutes=30,
    )
    offer = Offer(application_id=records.application.id)
    task = Task(
        title="Việc giả",
        assignee_id=account.id,
        created_by=records.other.id,
        job_id=records.job.id,
        application_id=records.application.id,
    )
    request = DataRequest(candidate_id=erased.id, kind="delete", requested_by_note="Bằng chứng giả")
    event = StageEvent(
        application_id=records.application.id,
        from_stage=ApplicationStage.screening,
        to_stage=ApplicationStage.submitted,
        actor_id=account.id,
        occurred_at=datetime.now(UTC),
    )
    zalo_template = ZaloTemplate(
        template_id="TPL_MATRIX_1",
        name="Mẫu Zalo giả",
        purpose="interview_invite",
        param_keys=["candidate_name"],
        is_active=True,
    )
    db_session.add_all([cv_file, template, zalo_template, interview, offer, task, request, event])
    db_session.flush()
    zalo_message = ZaloMessage(
        application_id=records.application.id,
        template_id=zalo_template.id,
        to_phone="84900000123",
        template_data={"candidate_name": "Ứng viên giả"},
        status="draft",
        created_by=records.other.id,
    )
    db_session.add(zalo_message)
    calendar_delivery_id = None
    if case.name.startswith(("calendar-", "service-calendar")):
        from app.services.calendar_sync import queue_calendar

        calendar_delivery_id = queue_calendar(db_session, interview)
    pub_delivery_id = None
    if case.name in {"job-unpublish", "service-pub-snapshot", "service-pub-receipt"}:
        from app.services.integration_events import queue_notification

        db_session.add(
            JobPublication(
                id=uuid4(),
                job_id=records.job.id,
                channel="webhook",
                status="published" if case.name == "job-unpublish" else "pending",
                action="publish",
                revision=1,
                synced_revision=1 if case.name == "job-unpublish" else 0,
            )
        )
        db_session.flush()
        pub_delivery_id = queue_notification(
            db_session,
            "job.publication_changed",
            uuid4(),
            {"job_id": str(records.job.id), "channel": "webhook", "revision": 1},
            datetime.now(UTC),
        )
    message = EmailMessage(
        application_id=records.application.id,
        template_id=template.id,
        to_email="matrix@example.invalid",
        subject="Thư giả",
        body_html="Nội dung giả",
        created_by=records.other.id,
    )
    placement = Placement(application_id=records.application.id, start_date=date(2026, 11, 15))
    db_session.add(message)
    if case.name in {"placement-edit", "placements-list", "placements-export"}:
        db_session.add(placement)
    if case.name.startswith("activities-"):
        db_session.add(
            Activity(
                type=ActivityType.stage_changed,
                actor_id=records.other.id,
                job_id=records.job.id,
                application_id=records.application.id,
                candidate_id=records.candidate.id,
                payload={"from_stage": "new", "to_stage": "screening"},
            )
        )
    report_id = report_recipient_id = report_delivery_id = report_event_id = None
    if case.name.startswith(("draft-", "service-report-")):
        from hr_ats_ai.report_narrative import EMPTY_REPORT_TEXT, SNAPSHOT_KEYS

        from app.services.report_delivery import prepare_deliveries

        report_manager = User(
            email="matrix-report-manager@example.invalid",
            full_name="Quản lý báo cáo giả",
            role=UserRole.admin,
            password_hash="synthetic-unused",
        )
        db_session.add(report_manager)
        db_session.flush()
        approved = case.name == "draft-retry" or case.name.startswith("service-report-")
        report = ReportDraft(
            kind="daily",
            from_date=date(2026, 11, 1),
            to_date=date(2026, 11, 2),
            as_of=datetime.now(UTC),
            snapshot={key: 0 for key in SNAPSHOT_KEYS},
            status="approved" if approved else "ready",
            text=EMPTY_REPORT_TEXT,
            ai_text=EMPTY_REPORT_TEXT,
            ai_model="fake",
            ai_prompt_version="v1",
            approved_by=report_manager.id if approved else None,
            approved_at=datetime.now(UTC) if approved else None,
            approved_revision=1 if approved else None,
        )
        db_session.add(report)
        db_session.flush()
        report_id, report_recipient_id = report.id, report_manager.id
        if approved:
            telegram = case.name.startswith("service-report-")
            prepare_deliveries(
                db_session,
                report,
                report_manager,
                [] if telegram else [report_manager.id],
                telegram,
            )
            delivery = db_session.scalar(
                select(ReportDelivery).where(ReportDelivery.report_id == report.id)
            )
            report_delivery_id, report_event_id = delivery.id, delivery.integration_event_id
            if case.name == "draft-retry":
                delivery.status = "failed"
                report_mail = db_session.get(EmailMessage, delivery.email_message_id)
                report_mail.status, report_mail.scheduled_for = "failed", None
            elif case.name == "service-report-receipt":
                delivery.status = "sending"
    db_session.commit()
    published = Mock()
    for task_object in (
        tasks.process_cv_file,
        tasks.score_application,
        tasks.rescore_job,
        email.send_email_message,
        zalo_worker.send_zalo_message,
        reports.generate_report_draft,
    ):
        monkeypatch.setattr(task_object, "apply_async", published)
    csrf = security.new_csrf(settings)
    service_auth = {}
    if scope == "integration":
        _, token = issue_token(
            db_session, account.id, list(SERVICE_SCOPES), datetime.now(UTC) + timedelta(days=1)
        )
        db_session.commit()
        service_auth = {"Authorization": f"Bearer {token}"}
    elif scope != "anonymous":
        user_session = UserSession(
            user_id=account.id,
            refresh_version=0,
            device_label="Matrix Test",
            expires_at=datetime.now(UTC) + timedelta(days=7),
        )
        db_session.add(user_session)
        db_session.commit()
        client.cookies.set("csrf_token", csrf)
        client.cookies.set(
            "access_token",
            security.encode_token(
                account,
                "access",
                csrf,
                settings,
                session_id=user_session.id,
                session_version=0,
            ),
        )
    if scope == "inactive":
        account.is_active = False
        db_session.commit()
    ids = {
        "job_id": str(records.job.id),
        "candidate_id": str(records.candidate.id),
        "application_id": str(records.application.id),
        "free_id": str(free.id),
        "unit_id": str(records.job.hiring_unit_id),
        "actor_id": str(account.id),
        "other_id": str(records.other.id),
        "new_owner_id": str(account.id if scope != "owner" else records.other.id),
        "cv_file_id": str(cv_file.id),
        "file_id": str(cv_file.id),
        "calendar_delivery_id": str(calendar_delivery_id),
        "google_event_id": "ats" + interview.id.hex,
        "template_id": str(template.id),
        "message_id": str(message.id),
        "interview_id": str(interview.id),
        "offer_id": str(offer.id),
        "placement_id": str(placement.id),
        "task_id": str(task.id),
        "request_id": str(request.id),
        "consent_at": (datetime.now(UTC) - timedelta(minutes=1)).isoformat(),
        "scheduled_at": interview.scheduled_at.isoformat(),
        "kind": "overdue",
        "report_id": str(report_id),
        "report_recipient_id": str(report_recipient_id),
        "report_delivery_id": str(report_delivery_id),
        "report_event_id": str(report_event_id),
        "channel": "webhook",
        "pub_delivery_id": str(pub_delivery_id),
        "zalo_template_id": str(zalo_template.id),
        "zalo_message_id": str(zalo_message.id),
        "target": "imap",
    }
    return ids, records, published, service_auth


@pytest.mark.parametrize("scope", SCOPES)
@pytest.mark.parametrize("case", CASES, ids=lambda case: case.name)
def test_spec07_endpoint_matrix(client, db_session, account, matrix, scope, case):
    ids, records, published, service_auth = matrix
    allowed = case.policy == "all" or scope in {"admin", "lead"}
    if case.policy == "admin":
        allowed = scope == "admin"
    if case.policy == "job":
        allowed = scope in {"admin", "lead", "owner", "member"}
    expected = case.status if allowed else 403
    if scope in {"anonymous", "inactive"}:
        expected = 401
    if case.policy == "service":
        expected = case.status if scope == "integration" else 401
    elif scope == "integration":
        expected = 401
    models = (
        Activity,
        AuditLog,
        Application,
        Candidate,
        CvFile,
        EmailMessage,
        Task,
        DataRequest,
        ReportDraft,
        ReportDelivery,
        IntegrationEvent,
        JobPublication,
        ZaloTemplate,
        ZaloMessage,
    )
    before = [db_session.scalar(select(func.count()).select_from(model)) for model in models]
    old_name, old_title, old_owner = (
        records.candidate.full_name,
        records.job.title,
        records.job.owner_id,
    )
    kwargs = {
        "params": resolve(case.params, ids),
        "headers": csrf_headers(client) | service_auth,
    }
    if case.body is not None:
        kwargs["json"] = resolve(case.body, ids)
    if case.name.startswith("upload-"):
        kwargs["files"] = [("files", ("synthetic.pdf", PDF, "application/pdf"))]
        kwargs["data"] = {"job_id": ids["job_id"]} if case.name == "upload-job" else {}
    response = client.request(case.method, "/api/v1" + case.path.format_map(ids), **kwargs)
    assert response.status_code == expected, response.text
    if expected in {401, 403}:
        code = "UNAUTHORIZED" if expected == 401 else "FORBIDDEN"
        if expected == 401 and case.policy == "service":
            code = "INVALID_SERVICE_TOKEN"
        assert response.json()["error"]["code"] == code
        if case.name == "service-cv" and scope == "integration":
            before[models.index(AuditLog)] += 1
            denied = db_session.scalar(
                select(AuditLog).where(AuditLog.action == "integration.access")
            )
            assert denied.details == {"scope": "cv:upload", "authorized": False}
        assert "matrix@example.invalid" not in response.text
        assert [
            db_session.scalar(select(func.count()).select_from(model)) for model in models
        ] == before
        db_session.refresh(records.candidate)
        db_session.refresh(records.job)
        assert (records.candidate.full_name, records.job.title, records.job.owner_id) == (
            old_name,
            old_title,
            old_owner,
        )
        published.assert_not_called()
    elif case.name in {"bank-search", "bank-semantic"}:
        for row in response.json()["items"]:
            assert (
                not {
                    "email",
                    "phone",
                    "extracted_text",
                    "anonymized_text",
                    "embedding",
                    "cv_files",
                    "applications",
                }
                & row.keys()
            )
    elif case.name in {
        "jobs-list",
        "tasks-list",
        "interviews-list",
        "placements-list",
        "activities-list",
    }:
        assert response.json()["total"] == (0 if scope in {"outsider", "revoked"} else 1)
    elif case.name == "cv-review-list":
        assert response.json()["total"] == int(scope in {"admin", "lead", "owner", "member"})
    elif (
        case.name.startswith("report-")
        and scope not in {"admin", "lead"}
        and not case.path.endswith(".xlsx")
    ):
        assert response.json()["period"]["recruiter_id"] == ids["actor_id"]
        if case.name == "report-recruiters":
            assert {row["recruiter_id"] for row in response.json()["items"]} == {ids["actor_id"]}


def test_permission_inventory_covers_every_business_endpoint(app):
    # Public health and auth have separate exhaustive token/CSRF/concurrency suites.
    excluded = {("GET", "/health")}
    schema = app.openapi()
    operations = {
        (method.upper(), path.removeprefix("/api/v1"))
        for path, methods in schema["paths"].items()
        for method in methods
        if method in {"get", "post", "patch", "put", "delete"}
        if not path.startswith("/api/v1/auth/")
    }
    # Free_id is the same route placeholder as candidate_id.
    covered = {
        (
            case.method,
            case.path.replace("{free_id}", "{candidate_id}")
            .replace("{other_id}", "{user_id}")
            .replace("{zalo_template_id}", "{template_id}")
            .replace("{zalo_message_id}", "{message_id}"),
        )
        for case in CASES
    }
    assert operations == covered | excluded
