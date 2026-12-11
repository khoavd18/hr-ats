"""T47 tests: LLM usage capture, Redis queue depth fallback, and admin operations endpoint."""

from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

import pytest
from hr_ats_ai.llm import FakeLLM, capture_llm_usage
from hr_ats_ai.parse import parse_cv
from hr_ats_ai.report_narrative import generate_report_narrative
from hr_ats_ai.score import score_cv
from redis import Redis
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.config import get_settings
from app.core.redis import get_redis
from app.core.security import hash_password
from app.models import CvFile, HiringUnit, Job, LlmUsageEvent, User
from app.models.enums import CandidateSource, HiringUnitKind, JobStatus, ProcessingStatus
from app.models.users import UserRole
from tests.auth_helpers import PASSWORD, sign_in


def test_capture_llm_usage_collects_parallel_parse_score_and_report_calls():
    client = FakeLLM()
    with capture_llm_usage() as parse_records:
        parse_cv("Họ tên: Ứng viên Giả\nKỹ năng: Python, SQL\nSố năm kinh nghiệm: 3", client=client)
    assert len(parse_records) == 3
    assert all(
        r.provider == "fake" and r.outcome == "ok" and r.duration_ms >= 0 for r in parse_records
    )

    with capture_llm_usage() as score_records:
        score_cv(
            "[TÊN]\nKỹ năng: Python, SQL\nSố năm kinh nghiệm: 3",
            job_title="Lập trình viên",
            job_description="Mô tả giả",
            must_have=["Python"],
            nice_to_have=["SQL"],
            client=client,
        )
    assert len(score_records) == 1
    assert score_records[0].outcome == "ok"

    with capture_llm_usage() as report_records:
        generate_report_narrative(
            {
                "new_cvs": 2,
                "screened": 1,
                "submitted": 0,
                "interviews": 0,
                "offers": 0,
                "placements": 0,
                "overdue_jobs": 0,
            },
            client=client,
        )
    assert len(report_records) == 1
    assert report_records[0].outcome == "ok"


def test_operations_endpoint_aggregates_usage_pipelines_and_optional_cost(
    app, client, account, db_session
):
    unit = HiringUnit(name="Khối giả", kind=HiringUnitKind.department)
    db_session.add(unit)
    db_session.flush()
    job = Job(
        title="Kỹ sư Dữ liệu giả",
        description="Mô tả công việc giả",
        hiring_unit_id=unit.id,
        owner_id=account.id,
        status=JobStatus.open,
        must_have=["Python"],
    )
    db_session.add(job)
    db_session.flush()

    now = datetime.now(UTC)
    db_session.add_all(
        [
            CvFile(
                original_filename="done.pdf",
                mime_type="application/pdf",
                size_bytes=1024,
                sha256="a" * 64,
                storage_key="k1",
                status=ProcessingStatus.done,
                source=CandidateSource.upload,
                job_id=job.id,
                uploaded_by=account.id,
            ),
            CvFile(
                original_filename="failed.pdf",
                mime_type="application/pdf",
                size_bytes=1024,
                sha256="b" * 64,
                storage_key="k2",
                status=ProcessingStatus.failed,
                processing_code="CV_EXTRACTION_FAILED",
                source=CandidateSource.upload,
                job_id=job.id,
                uploaded_by=account.id,
            ),
            CvFile(
                original_filename="purged-failed.pdf",
                mime_type="application/pdf",
                size_bytes=1024,
                sha256=None,
                storage_key=None,
                status=ProcessingStatus.failed,
                processing_code=None,
                source=CandidateSource.upload,
                job_id=job.id,
                uploaded_by=account.id,
            ),
            LlmUsageEvent(
                task="parse_cv",
                provider="anthropic",
                model="approved-model-v1",
                outcome="retry_http",
                input_tokens=None,
                output_tokens=None,
                duration_ms=4000.0,
                job_id=job.id,
                created_at=now - timedelta(days=1),
            ),
            LlmUsageEvent(
                task="parse_cv",
                provider="anthropic",
                model="approved-model-v1",
                outcome="ok",
                input_tokens=1000,
                output_tokens=200,
                duration_ms=250.0,
                job_id=job.id,
                created_at=now - timedelta(days=1),
            ),
            LlmUsageEvent(
                task="score_cv",
                provider="anthropic",
                model="approved-model-v1",
                outcome="provider_error",
                input_tokens=500,
                output_tokens=0,
                duration_ms=750.0,
                job_id=job.id,
                created_at=now - timedelta(days=2),
            ),
            # Outside 7-day window
            LlmUsageEvent(
                task="report_narrative",
                provider="anthropic",
                model="approved-model-v1",
                outcome="ok",
                input_tokens=9999,
                output_tokens=9999,
                duration_ms=100.0,
                created_at=now - timedelta(days=20),
            ),
        ]
    )
    db_session.commit()

    sign_in(client)

    # Without unit pricing configured -> estimated_cost_usd is None
    resp = client.get("/api/v1/settings/operations?days=7")
    assert resp.status_code == 200
    assert resp.headers["cache-control"] == "no-store"
    data = resp.json()
    assert data["window_days"] == 7
    assert data["pricing_configured"] is False
    assert data["queues"]["available"] is True
    assert data["cv_pipeline"]["done_in_window"] == 1
    assert data["cv_pipeline"]["failed_in_window"] == 2
    assert data["cv_pipeline"]["needs_review"] == 1
    assert data["cv_pipeline"]["failure_rate"] == pytest.approx(0.6667)
    assert data["ai_summary"] == {
        "total_calls": 2,
        "ok_calls": 1,
        "failed_calls": 1,
        "total_input_tokens": 1500,
        "total_output_tokens": 200,
        "avg_duration_ms": 500.0,
        "estimated_cost_usd": None,
    }
    assert len(data["ai_by_model"]) == 2
    assert data["ai_by_job"] == [
        {
            "job_id": str(job.id),
            "job_title": "Kỹ sư Dữ liệu giả",
            "calls": 2,
            "input_tokens": 1500,
            "output_tokens": 200,
            "estimated_cost_usd": None,
        }
    ]

    # With unit pricing configured -> computes exact USD
    priced = get_settings().model_copy(
        update={"llm_input_cost_per_1m_usd": 3.0, "llm_output_cost_per_1m_usd": 15.0}
    )
    app.dependency_overrides[get_settings] = lambda: priced
    priced_resp = client.get("/api/v1/settings/operations?days=7")
    assert priced_resp.status_code == 200
    priced_data = priced_resp.json()
    assert priced_data["pricing_configured"] is True
    # 1500 / 1e6 * 3 + 200 / 1e6 * 15 = 0.0045 + 0.003 = 0.0075
    assert priced_data["ai_summary"]["estimated_cost_usd"] == pytest.approx(0.0075)
    assert priced_data["ai_by_job"][0]["estimated_cost_usd"] == pytest.approx(0.0075)


def test_operations_handles_redis_outage_and_blocks_non_admins(app, client, account, db_session):
    broken_redis = Mock(spec=Redis)
    broken_redis.llen.side_effect = RedisConnectionError("synthetic-redis-down")
    app.dependency_overrides[get_redis] = lambda: broken_redis

    sign_in(client)
    resp = client.get("/api/v1/settings/operations")
    assert resp.status_code == 200
    assert resp.json()["queues"] == {
        "available": False,
        "ai": None,
        "email": None,
        "default": None,
    }
    assert "synthetic-redis-down" not in resp.text

    lead = User(
        email="lead-ops@example.invalid",
        full_name="Trưởng nhóm giả",
        role=UserRole.lead,
        password_hash=hash_password(PASSWORD),
    )
    db_session.add(lead)
    db_session.commit()
    client.cookies.clear()
    sign_in(client, lead.email)
    assert client.get("/api/v1/settings/operations").status_code == 403
