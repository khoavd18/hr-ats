import re
from functools import lru_cache
from pathlib import Path
from typing import Literal, Self
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parents[2]
BACKEND_VAR_DIR = BACKEND_ROOT / "var"
REPO_ROOT = BACKEND_ROOT.parents[1]
MICROSOFT_TENANT_PATTERN = re.compile(
    r"^(?:common|organizations|consumers|"
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}|"
    r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?"
    r"(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)+)$",
    re.ASCII,
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    app_env: Literal["dev", "test", "prod"] = "dev"
    secret_key: SecretStr = SecretStr("change-me")
    database_url: str = Field(
        default="postgresql+psycopg://hr:hr@localhost:5432/hr_ats", repr=False
    )
    redis_url: str = Field(default="redis://localhost:6379/0", repr=False)
    storage_backend: Literal["local", "s3"] = "local"
    storage_local_dir: Path = Path("var/storage")
    s3_endpoint: str = ""
    s3_bucket: str = ""
    s3_access_key: SecretStr = SecretStr("")
    s3_secret_key: SecretStr = SecretStr("")
    llm_provider: Literal["fake", "anthropic", "openai", "ollama"] = "fake"
    llm_model: str = ""
    llm_input_cost_per_1m_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    llm_output_cost_per_1m_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    score_must_weight: float = Field(default=0.75, ge=0, le=1, allow_inf_nan=False)
    score_partial_value: float = Field(default=0.5, ge=0, le=1, allow_inf_nan=False)
    score_high_threshold: int = Field(default=75, ge=0, le=100)
    score_unknown_threshold: float = Field(default=0.5, gt=0, le=1, allow_inf_nan=False)
    score_min_text_length: int = Field(default=300, ge=0)
    anthropic_api_key: SecretStr = SecretStr("")
    openai_api_key: SecretStr = SecretStr("")
    ollama_base_url: str = "http://localhost:11434"
    embedding_provider: Literal["fake", "local"] = "fake"
    embedding_model: str = "BAAI/bge-m3"
    embedding_dim: int = Field(default=1024, gt=0)
    ocr_enabled: bool = True
    tesseract_langs: str = "vie+eng"
    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_user: str = ""
    smtp_password: SecretStr = SecretStr("")
    smtp_from: str = "Tuyển dụng <tuyendung@example.com>"
    smtp_tls: bool = False
    smtp_auth_mode: Literal["password", "google_oauth2", "microsoft_oauth2"] = "password"
    email_rate_limit_per_hour: int = Field(default=200, ge=1)
    login_rate_limit_per_minute: int = Field(default=30, ge=1, le=10000)
    upload_rate_limit_per_minute: int = Field(default=20, ge=1, le=10000)
    imap_enabled: bool = False
    imap_host: str = ""
    imap_user: str = ""
    imap_password: SecretStr = SecretStr("")
    imap_auth_mode: Literal["password", "google_oauth2", "microsoft_oauth2"] = "password"
    imap_folder: str = "INBOX"
    email_oauth_client_id: str = ""
    email_oauth_client_secret: SecretStr = SecretStr("")
    email_oauth_refresh_token: SecretStr = SecretStr("")
    email_oauth_tenant_id: str = "common"
    smtp_oauth_client_id: str = ""
    smtp_oauth_client_secret: SecretStr = SecretStr("")
    smtp_oauth_refresh_token: SecretStr = SecretStr("")
    smtp_oauth_tenant_id: str = ""
    imap_oauth_client_id: str = ""
    imap_oauth_client_secret: SecretStr = SecretStr("")
    imap_oauth_refresh_token: SecretStr = SecretStr("")
    imap_oauth_tenant_id: str = ""
    n8n_overdue_enabled: bool = False
    n8n_overdue_webhook_url: str = Field(default="", repr=False)
    n8n_overdue_webhook_key: SecretStr = SecretStr("")
    n8n_overdue_user_id: UUID | None = None
    integration_webhooks_enabled: bool = False
    integration_webhook_origin: str = Field(default="", repr=False)
    integration_webhook_secret: SecretStr = SecretStr("")
    integration_cv_intake_enabled: bool = False
    integration_rate_limit_per_minute: int = Field(default=30, ge=1, le=10000)
    zalo_zns_enabled: bool = False
    zalo_oa_app_id: str = ""
    zalo_oa_secret_key: SecretStr = SecretStr("")
    zalo_oa_refresh_token: SecretStr = SecretStr("")
    zalo_zns_rate_limit_per_hour: int = Field(default=200, ge=1, le=5000)
    hiring_unit_label: str = "Đơn vị tuyển"
    data_retention_months: int = Field(default=24, ge=1)
    frontend_origin: str = "http://localhost:3000"
    # Do not let an operating-system TZ override Vietnamese business-day boundaries.
    tz: Literal["Asia/Ho_Chi_Minh"] = Field(
        default="Asia/Ho_Chi_Minh", validation_alias="APP_TIMEZONE"
    )

    @model_validator(mode="after")
    def validate_production_signing_key(self) -> Self:
        key = self.secret_key.get_secret_value()
        if self.app_env == "prod" and (
            key.strip() in {"", "change-me"}
            or "thay-bang-" in key.casefold()
            or len(key.encode("utf-8")) < 32
        ):
            raise ValueError("SECRET_KEY must be non-default and at least 32 UTF-8 bytes in prod")
        return self

    @model_validator(mode="after")
    def validate_n8n_overdue(self) -> Self:
        if not self.n8n_overdue_enabled:
            return self
        url = urlsplit(self.n8n_overdue_webhook_url)
        port = url.port
        if (
            not url.hostname
            or port == 0
            or url.username is not None
            or url.password is not None
            or url.query
            or url.fragment
            or not url.path.startswith("/webhook/")
            or (
                url.scheme != "https"
                and (
                    url.scheme != "http"
                    or url.hostname not in {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
                )
            )
        ):
            raise ValueError(
                "N8N_OVERDUE_WEBHOOK_URL must be a production webhook on HTTPS or local HTTP"
            )
        key = self.n8n_overdue_webhook_key.get_secret_value()
        if not key or any(not 33 <= ord(character) <= 126 for character in key):
            raise ValueError("N8N_OVERDUE_WEBHOOK_KEY must be set to an ASCII token")
        if self.n8n_overdue_user_id is None:
            raise ValueError("N8N_OVERDUE_USER_ID must be set")
        return self

    @model_validator(mode="after")
    def validate_integration_webhooks(self) -> Self:
        if not self.integration_webhooks_enabled:
            return self
        origin = self.integration_webhook_origin
        url = urlsplit(origin)
        local_http = (
            self.app_env != "prod"
            and url.scheme == "http"
            and url.hostname in {"localhost", "127.0.0.1", "::1", "host.docker.internal"}
        )
        if (
            (url.scheme != "https" and not local_http)
            or not url.hostname
            or url.port == 0
            or url.username is not None
            or any(character.isspace() or character == "\\" for character in origin)
            or origin != f"{url.scheme}://{url.netloc}"
        ):
            raise ValueError("INTEGRATION_WEBHOOK_ORIGIN must be an HTTPS origin or local dev HTTP")
        if len(self.integration_webhook_secret.get_secret_value().strip().encode()) < 32:
            raise ValueError("INTEGRATION_WEBHOOK_SECRET must be at least 32 UTF-8 bytes")
        return self

    @model_validator(mode="after")
    def validate_email_oauth_tenant(self) -> Self:
        smtp_dedicated = any(
            (
                self.smtp_oauth_client_id.strip(),
                self.smtp_oauth_client_secret.get_secret_value().strip(),
                self.smtp_oauth_refresh_token.get_secret_value().strip(),
                self.smtp_oauth_tenant_id.strip(),
            )
        )
        imap_dedicated = any(
            (
                self.imap_oauth_client_id.strip(),
                self.imap_oauth_client_secret.get_secret_value().strip(),
                self.imap_oauth_refresh_token.get_secret_value().strip(),
                self.imap_oauth_tenant_id.strip(),
            )
        )
        if (
            {self.smtp_auth_mode, self.imap_auth_mode} == {"google_oauth2", "microsoft_oauth2"}
            and not smtp_dedicated
            and not imap_dedicated
        ):
            raise ValueError(
                "SMTP_AUTH_MODE and IMAP_AUTH_MODE cannot mix google_oauth2 and microsoft_oauth2"
            )
        if self.smtp_auth_mode == "microsoft_oauth2":
            smtp_tenant = (
                (self.smtp_oauth_tenant_id.strip() or "common")
                if smtp_dedicated
                else self.email_oauth_tenant_id.strip()
            )
            if not MICROSOFT_TENANT_PATTERN.fullmatch(smtp_tenant):
                raise ValueError(
                    "SMTP_OAUTH_TENANT_ID/EMAIL_OAUTH_TENANT_ID must be common, organizations, "
                    "consumers, UUID or domain"
                )
        if self.imap_auth_mode == "microsoft_oauth2":
            imap_tenant = (
                (self.imap_oauth_tenant_id.strip() or "common")
                if imap_dedicated
                else self.email_oauth_tenant_id.strip()
            )
            if not MICROSOFT_TENANT_PATTERN.fullmatch(imap_tenant):
                raise ValueError(
                    "IMAP_OAUTH_TENANT_ID/EMAIL_OAUTH_TENANT_ID must be common, organizations, "
                    "consumers, UUID or domain"
                )
        if self.app_env == "prod" and self.smtp_auth_mode != "password" and not self.smtp_tls:
            raise ValueError("SMTP_TLS must be true in prod when SMTP_AUTH_MODE uses OAuth2")
        return self

    @field_validator("storage_local_dir")
    @classmethod
    def resolve_storage_dir(cls, value: Path) -> Path:
        # Keep the default in the backend and honor existing custom paths.
        if value == Path("var/storage"):
            return BACKEND_VAR_DIR / "storage"
        return value if value.is_absolute() else REPO_ROOT / value

    @field_validator("frontend_origin")
    @classmethod
    def validate_origin(cls, value: str) -> str:
        parsed = urlsplit(value)
        if (
            parsed.scheme not in {"http", "https"}
            or not parsed.netloc
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or parsed.username
            or parsed.password
        ):
            raise ValueError("FRONTEND_ORIGIN must be a single HTTP(S) origin")
        return value.rstrip("/")


@lru_cache
def get_settings() -> Settings:
    return Settings()
