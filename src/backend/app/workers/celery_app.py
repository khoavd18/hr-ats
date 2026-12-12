from celery import Celery
from celery.schedules import crontab
from celery.signals import setup_logging
from kombu import Queue

from app.core.config import Settings, get_settings
from app.core.logging import configure_logging


def create_celery_app(settings: Settings) -> Celery:
    testing = settings.app_env == "test"
    application = Celery(
        "hr_ats",
        broker="memory://" if testing else settings.redis_url,
        backend="cache+memory://" if testing else settings.redis_url,
        include=[
            "app.workers.tasks",
            "app.workers.email",
            "app.workers.password_reset",
            "app.email.inbound",
            "app.workers.reminders",
            "app.workers.overdue_webhook",
            "app.workers.integration_webhooks",
            "app.workers.reports",
            "app.workers.retention",
            "app.workers.zalo",
        ],
    )
    application.conf.update(
        task_queues=tuple(
            Queue(name, exchange=name, routing_key=name) for name in ("ai", "email", "default")
        ),
        task_default_queue="default",
        task_create_missing_queues=False,
        task_routes={
            **{
                name: {"queue": "ai"}
                for name in (
                    "process_cv_file",
                    "score_application",
                    "rescore_job",
                    "generate_report_draft",
                )
            },
            **{
                name: {"queue": "email"}
                for name in (
                    "send_email_message",
                    "send_password_reset_email",
                    "send_zalo_message",
                    "poll_inbox",
                    "remind_due_tasks",
                )
            },
        },
        task_always_eager=testing,
        task_eager_propagates=testing,
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        task_ignore_result=True,
        task_publish_retry=False,
        broker_connection_timeout=3,
        broker_transport_options={"socket_connect_timeout": 3, "socket_timeout": 3},
        worker_hijack_root_logger=False,
        timezone="Asia/Ho_Chi_Minh",
        enable_utc=True,
        beat_schedule={
            **(
                {"poll-inbox": {"task": "poll_inbox", "schedule": 300.0}}
                if settings.imap_enabled
                else {}
            ),
            "retention": {"task": "enforce_retention", "schedule": crontab(hour=2, minute=0)},
            "followup-tasks": {"task": "generate_followup_tasks", "schedule": 3600.0},
            "due-tasks": {"task": "remind_due_tasks", "schedule": crontab(hour=8, minute=0)},
            **(
                {
                    "queue-overdue-webhook": {
                        "task": "queue_overdue_webhook",
                        "schedule": crontab(hour=8, minute=0),
                    },
                }
                if settings.n8n_overdue_enabled
                or (
                    settings.integration_webhooks_enabled
                    and settings.n8n_overdue_user_id is not None
                )
                else {}
            ),
            **(
                {
                    "deliver-overdue-webhook": {
                        "task": "deliver_overdue_webhook",
                        "schedule": 60.0,
                    },
                }
                if settings.n8n_overdue_enabled and not settings.integration_webhooks_enabled
                else {}
            ),
            "daily-report": {
                "task": "generate_daily_report",
                "schedule": crontab(hour=18, minute=0),
            },
            "recover-report-deliveries": {
                "task": "recover_report_deliveries",
                "schedule": 60.0,
            },
            "recover-stuck-zalo": {
                "task": "recover_stuck_zalo_messages",
                "schedule": 300.0,
            },
            **(
                {
                    "deliver-integration-webhooks": {
                        "task": "deliver_integration_webhooks",
                        "schedule": 60.0,
                    },
                }
                if settings.integration_webhooks_enabled
                else {}
            ),
            "weekly-report": {
                "task": "generate_weekly_report",
                "schedule": crontab(hour=8, minute=30, day_of_week=1),
            },
        },
    )
    return application


@setup_logging.connect
def configure_worker_logging(**kwargs) -> None:
    configure_logging()


celery_app = create_celery_app(get_settings())
