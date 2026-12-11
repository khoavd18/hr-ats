"""Disposable local API with FakeLLM/eager workers for T14 browser acceptance.

Run with ``uv run python -m tests.ranking_browser_server``. Creating
``src/backend/var/t14-browser.stop`` gracefully stops this run and removes its DB.
"""

import os
from datetime import UTC, date, datetime, timedelta
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from uuid import UUID, uuid4

import psycopg
import uvicorn
from alembic import command
from alembic.config import Config
from psycopg import sql
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import BACKEND_ROOT, BACKEND_VAR_DIR, Settings, get_settings
from app.core.db import build_engine, get_engine
from tests.calendar_browser_receiver import FakeCalendar
from tests.integration_browser_receiver import fake_integration_receiver
from tests.report_browser_receiver import FakeReport


def seed_bank(session: Session, directory: str) -> None:
    """Two contact-free, synthetic duplicate CVs for T16's real-browser flow."""
    from docx import Document
    from hr_ats_ai.embed import FakeEmbedder

    from app.models.candidates import Candidate, CvFile
    from app.models.enums import ProcessingStatus
    from app.storage.local import LocalStorage

    text = "Kế toán Excel báo cáo tài chính. " * 20
    vector = FakeEmbedder(get_settings().embedding_dim).embed([text])[0]
    candidates = [
        Candidate(
            full_name=f"Ứng viên giả kho {label}",
            current_title="Kế toán",
            skills=["Excel", "Kế toán"],
            years_experience=4,
            location="Địa điểm giả",
            retention_until=date(2099, 1, 1),
            anonymized_text=text,
            embedding=vector,
        )
        for label in ("A", "B")
    ]
    session.add_all(candidates)
    # T23 must not share the two records merged by the concurrent T16 browser test.
    session.add(
        Candidate(
            full_name="Ứng viên giả thiếu email T23",
            retention_until=date(2099, 1, 1),
            anonymized_text=text,
            embedding=vector,
        )
    )
    session.flush()
    storage = LocalStorage(Path(directory))
    mime = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    for candidate in candidates:
        document = Document()
        document.add_paragraph(candidate.full_name)
        document.add_paragraph(text)
        output = BytesIO()
        document.save(output)
        data = output.getvalue()
        session.add(
            CvFile(
                candidate_id=candidate.id,
                storage_key=storage.put(data, mime),
                original_filename="cv-gia-kho.docx",
                mime_type=mime,
                size_bytes=len(data),
                sha256=sha256(data).hexdigest(),
                status=ProcessingStatus.done,
                extracted_text=text,
                parsed_json={"possible_duplicate_of": str(candidates[1].id)}
                if candidate == candidates[0]
                else {},
            )
        )


def main() -> None:
    url = make_url(Settings().database_url)
    if url.host not in {"localhost", "127.0.0.1", "::1"}:
        raise RuntimeError("Browser fixture requires localhost PostgreSQL")
    name = "hr_ats_test_t14_" + uuid4().hex
    BACKEND_VAR_DIR.mkdir(parents=True, exist_ok=True)
    stop_file = BACKEND_VAR_DIR / "t14-browser.stop"
    if stop_file.exists():
        raise RuntimeError("Remove the previous T14 stop file before starting")
    url = url.set(host="127.0.0.1", database=name)
    with (
        FakeCalendar() as calendar,
        FakeReport() as report,
        fake_integration_receiver(calendar=calendar, report=report) as (
            integration_origin,
            integration_secret,
        ),
        TemporaryDirectory(prefix="hr_ats_t14_", dir=BACKEND_VAR_DIR) as directory,
        psycopg.connect(
            **url.set(database="postgres").translate_connect_args(
                database="dbname", username="user"
            ),
            autocommit=True,
            connect_timeout=3,
        ) as admin,
    ):
        admin.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
        os.environ.update(
            APP_ENV="test",
            DATABASE_URL=url.render_as_string(hide_password=False),
            SECRET_KEY=f"synthetic-browser-signing-key-{uuid4().hex}",
            LLM_PROVIDER="fake",
            EMBEDDING_PROVIDER="fake",
            STORAGE_BACKEND="local",
            STORAGE_LOCAL_DIR=directory,
            INTEGRATION_WEBHOOKS_ENABLED="true",
            INTEGRATION_WEBHOOK_ORIGIN=integration_origin,
            INTEGRATION_WEBHOOK_SECRET=integration_secret,
            N8N_OVERDUE_ENABLED="false",
        )
        get_settings.cache_clear()
        # Import after selecting the isolated DB and eager Celery configuration.
        from app.api.dependencies import CurrentUser
        from app.core.security import hash_password
        from app.main import create_app
        from app.models.users import User, UserRole
        from app.workers.reminders import generate_followup_tasks

        engine = build_engine(get_settings().database_url)
        done = Event()
        delivery = None
        try:
            with engine.begin() as connection:
                config = Config(str(BACKEND_ROOT / "alembic.ini"))
                config.attributes["connection"] = connection
                command.upgrade(config, "head")
            with Session(engine) as session:
                for login, role in (
                    ("admin", UserRole.admin),
                    ("recruiter", UserRole.recruiter),
                    ("ranking", UserRole.admin),
                    ("profile", UserRole.admin),
                    ("bank", UserRole.admin),
                    ("recruitment", UserRole.admin),
                    ("email-templates", UserRole.lead),
                    ("email", UserRole.admin),
                    ("mailbox", UserRole.lead),
                    ("tasks", UserRole.lead),
                    ("privacy", UserRole.admin),
                    ("t33", UserRole.admin),
                    ("t33-outsider", UserRole.recruiter),
                    ("t38", UserRole.admin),
                    ("report-approval", UserRole.admin),
                ):
                    session.add(
                        User(
                            email=f"browser-{login}@example.invalid",
                            full_name=f"Tài khoản giả {role}",
                            role=role,
                            password_hash=hash_password("synthetic-browser-password"),
                        )
                    )
                seed_bank(session, directory)
                session.commit()
                from app.scripts.seed import seed_catalog

                seed_catalog(session)
                from tests.upgrade_browser_data import seed_upgrade

                upgrade_info = seed_upgrade(session, directory, calendar)
                from sqlalchemy import select

                from app.models.integrations import WebhookEndpoint
                from app.services.integration_events import PATHS
                from app.services.integration_tokens import issue_token

                sponsor = session.scalar(
                    select(User).where(User.email == "browser-report-approval@example.invalid")
                )
                assert sponsor is not None
                _, report_token = issue_token(
                    session, sponsor.id, ["reports:deliver"], datetime.now(UTC) + timedelta(days=1)
                )
                report.configure(report_token)
                session.add(WebhookEndpoint(id=uuid4(), path=PATHS["daily-report"], enabled=True))
                session.commit()
            app = create_app()

            @app.post("/__e2e__/follow-up", status_code=204, include_in_schema=False)
            def run_followup(actor: CurrentUser) -> None:
                generate_followup_tasks.delay()

            @app.get("/__e2e__/upgrade-info", include_in_schema=False)
            def upgrade_fixture(actor: CurrentUser):
                from app.core.errors import AppError

                if actor.role != UserRole.admin:
                    raise AppError("FORBIDDEN", "Chỉ dùng cho kiểm thử quản trị.", 403)
                return upgrade_info

            @app.get("/__e2e__/calendar-state/{interview_id}", include_in_schema=False)
            def calendar_fixture(interview_id: UUID, actor: CurrentUser):
                from app.core.errors import AppError

                if actor.role != UserRole.admin:
                    raise AppError("FORBIDDEN", "Chỉ dùng cho kiểm thử quản trị.", 403)
                return calendar.snapshot(interview_id)

            @app.get("/__e2e__/report-deliveries", include_in_schema=False)
            def report_fixture(actor: CurrentUser):
                from app.core.errors import AppError

                if actor.role != UserRole.admin:
                    raise AppError("FORBIDDEN", "Chỉ dùng cho kiểm thử quản trị.", 403)
                return report.snapshot()

            from app.schemas.users import InputModel

            class ReportFailure(InputModel):
                fail: bool

            @app.post("/__e2e__/report-failure", status_code=204, include_in_schema=False)
            def report_failure(body: ReportFailure, actor: CurrentUser):
                from app.core.errors import AppError

                if actor.role != UserRole.admin:
                    raise AppError("FORBIDDEN", "Chỉ dùng cho kiểm thử quản trị.", 403)
                with report.lock:
                    report.fail_next = body.fail

            def deliver_calendar_events():
                from app.workers.integration_webhooks import deliver_next

                while not done.wait(0.2):
                    with Session(engine) as session:
                        if not deliver_next(session, get_settings(), datetime.now(UTC)):
                            continue

            delivery = Thread(target=deliver_calendar_events, daemon=True)
            delivery.start()

            server = uvicorn.Server(
                uvicorn.Config(
                    app,
                    host="127.0.0.1",
                    port=8000,
                    access_log=False,
                    timeout_graceful_shutdown=10,
                )
            )

            def watch_stop() -> None:
                while not done.wait(0.2):
                    if stop_file.exists():
                        done.set()
                        server.should_exit = True
                        return

            watcher = Thread(target=watch_stop, daemon=True)
            watcher.start()
            server.run()
        finally:
            done.set()
            if delivery is not None:
                delivery.join(timeout=35)
            engine.dispose()
            get_engine(get_settings().database_url).dispose()
            # The identifier is created above in this process, never accepted from input.
            admin.execute(sql.SQL("DROP DATABASE {}").format(sql.Identifier(name)))
            stop_file.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
