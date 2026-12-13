"""SMTP boundary: no protocol debugging, addresses, content or exceptions in logs."""

import base64
import smtplib
import ssl
from email.message import EmailMessage as MIMEMessage
from html.parser import HTMLParser

from app.core.config import Settings
from app.email.oauth2 import OAuth2TokenError, build_xoauth2_string, get_access_token


def plain_text(html: str) -> str:
    """Recover readable text from escaped Markdown and internal report tables."""

    class Text(HTMLParser):
        def handle_data(self, data: str) -> None:
            parts.append(data)

        def handle_starttag(self, tag: str, attrs) -> None:
            if tag in {"p", "br", "li", "tr", "h1", "h2", "h3"}:
                parts.append("\n")
            elif tag in {"td", "th"}:
                parts.append("\t")

    parts: list[str] = []
    parser = Text()
    parser.feed(html)
    parser.close()
    return "".join(parts).strip()


def _authenticate_xoauth2(smtp: smtplib.SMTP, settings: Settings) -> None:
    assert settings.smtp_auth_mode != "password"
    host = settings.smtp_host.strip().lower()
    if not settings.smtp_tls and (
        settings.app_env == "prod" or host not in {"localhost", "127.0.0.1", "::1"}
    ):
        raise smtplib.SMTPAuthenticationError(530, b"TLS required for XOAUTH2")
    user = settings.smtp_user.strip()
    if not user:
        raise smtplib.SMTPAuthenticationError(535, b"XOAUTH2 authentication failed")
    smtp.ehlo()
    for force_refresh in (False, True):
        try:
            access_token = get_access_token(
                settings.smtp_auth_mode,
                user,
                settings,
                channel="smtp",
                force_refresh=force_refresh,
            )
            encoded = base64.b64encode(
                build_xoauth2_string(user, access_token).encode("utf-8")
            ).decode("ascii")
        except OAuth2TokenError:
            raise smtplib.SMTPAuthenticationError(535, b"XOAUTH2 authentication failed") from None
        code, _ = smtp.docmd("AUTH", f"XOAUTH2 {encoded}")
        if code == 235:
            return
        if code == 334:
            smtp.docmd("")
    raise smtplib.SMTPAuthenticationError(535, b"XOAUTH2 authentication failed")


def deliver(settings: Settings, message: MIMEMessage, recipient: str) -> None:
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        if settings.smtp_tls:
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_auth_mode != "password":
            _authenticate_xoauth2(smtp, settings)
        elif settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password.get_secret_value())
        refused = smtp.send_message(message, to_addrs=[recipient])
        if refused:
            raise smtplib.SMTPException("SMTP delivery failed")


def verify_connection(settings: Settings) -> None:
    """Verify SMTP connectivity and authentication without sending any email."""
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        if settings.smtp_tls:
            smtp.starttls(context=ssl.create_default_context())
        if settings.smtp_auth_mode != "password":
            _authenticate_xoauth2(smtp, settings)
        elif settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password.get_secret_value())
        code, _ = smtp.noop()
        if code != 250:
            raise smtplib.SMTPException("SMTP health check failed")
