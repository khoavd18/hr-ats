"""Deliver password reset emails via SMTP without persisting raw tokens or logging PII."""

import html
import logging
from email.message import EmailMessage as MIMEMessage
from email.utils import format_datetime
from urllib.parse import urlencode
from uuid import UUID

from app.core import security
from app.core.config import get_settings
from app.email.smtp import deliver, plain_text
from app.models.users import PasswordResetToken, User
from app.workers.celery_app import celery_app
from app.workers.tasks import worker_session

logger = logging.getLogger(__name__)


def build_reset_email_html(full_name: str, reset_url: str) -> str:
    safe_name = html.escape(full_name)
    safe_url = html.escape(reset_url, quote=True)
    return (
        "<div style='font-family:sans-serif;line-height:1.6;color:#111827'>"
        f"<p>Xin chào {safe_name},</p>"
        "<p>Hệ thống tuyển dụng hr-ats nhận được yêu cầu đặt lại mật khẩu "
        "cho tài khoản của bạn.</p>"
        f"<p><a href='{safe_url}' style='display:inline-block;padding:10px 16px;"
        "background:#111827;color:#ffffff;text-decoration:none;border-radius:6px'>"
        "Đặt lại mật khẩu</a></p>"
        f"<p>Hoặc sao chép đường dẫn sau vào trình duyệt:<br>{safe_url}</p>"
        "<p>Liên kết có hiệu lực trong 30 phút và chỉ dùng một lần. "
        "Nếu bạn không yêu cầu thao tác này, vui lòng bỏ qua email này.</p>"
        "</div>"
    )


@celery_app.task(name="send_password_reset_email", acks_late=True)
def send_password_reset_email(token_id: str, raw_token: str) -> None:
    try:
        record_id = UUID(token_id)
    except (ValueError, TypeError, AttributeError):
        return
    with worker_session() as session:
        token_row = session.get(PasswordResetToken, record_id)
        now = security.utcnow()
        if token_row is None or token_row.used_at is not None or token_row.expires_at <= now:
            return
        user = session.get(User, token_row.user_id)
        if user is None or not user.is_active:
            return
        settings = get_settings()
        query = urlencode({"token": raw_token})
        reset_url = f"{settings.frontend_origin}/reset-password?{query}"
        body_html = build_reset_email_html(user.full_name, reset_url)
        message = MIMEMessage()
        message["From"] = settings.smtp_from
        message["To"] = user.email
        message["Subject"] = "Đặt lại mật khẩu tài khoản hr-ats"
        message["Date"] = format_datetime(now)
        message.set_content(plain_text(body_html))
        message.add_alternative(body_html, subtype="html")
        try:
            deliver(settings, message, user.email)
        except Exception:
            # Never log recipient address, raw token, or SMTP exception details.
            logger.warning(
                "Password reset email delivery failed",
                extra={"token_id": str(record_id)},
            )
