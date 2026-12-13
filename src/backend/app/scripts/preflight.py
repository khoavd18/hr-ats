"""Production/staging preflight checks without printing secrets or PII."""

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from typing import Literal
from urllib.parse import urlsplit

from alembic.config import Config as AlembicConfig
from alembic.script import ScriptDirectory
from hr_ats_ai.llm import get_llm_client
from pydantic import ValidationError
from redis import Redis
from sqlalchemy import text

from app.core.config import BACKEND_ROOT, Settings
from app.core.db import build_engine
from app.core.errors import AppError
from app.email.oauth2 import resolve_oauth_config

CheckStatus = Literal["ok", "warn", "fail"]
PLACEHOLDER_PREFIX = "THAY-BANG-"


@dataclass(frozen=True)
class CheckResult:
    name: str
    status: CheckStatus
    code: str
    message: str


def _check_llm(settings: Settings) -> CheckResult:
    if settings.app_env == "prod" and settings.llm_provider == "fake":
        return CheckResult(
            "llm",
            "fail",
            "PROD_FAKE_LLM",
            "Không được dùng LLM_PROVIDER=fake ở môi trường production.",
        )
    if settings.llm_provider != "fake":
        model = settings.llm_model.strip()
        if not model or PLACEHOLDER_PREFIX in model:
            return CheckResult(
                "llm",
                "fail",
                "LLM_MODEL_PLACEHOLDER",
                "Cần điền LLM_MODEL đã được phê duyệt trước khi chạy thật.",
            )
    try:
        get_llm_client(settings)
    except AppError:
        return CheckResult(
            "llm",
            "fail",
            "LLM_CONFIGURATION_ERROR",
            "Cấu hình LLM chưa hợp lệ hoặc thiếu API key.",
        )
    return CheckResult("llm", "ok", "LLM_CONFIG_OK", "Cấu hình LLM hợp lệ.")


def _check_embedding(settings: Settings) -> CheckResult:
    if settings.app_env == "prod" and settings.embedding_provider == "fake":
        return CheckResult(
            "embedding",
            "fail",
            "PROD_FAKE_EMBEDDING",
            "Không được dùng EMBEDDING_PROVIDER=fake ở môi trường production.",
        )
    if settings.embedding_provider == "local":
        if importlib.util.find_spec("sentence_transformers") is None:
            return CheckResult(
                "embedding",
                "fail",
                "LOCAL_EMBEDDING_MISSING_DEP",
                "Thiếu sentence-transformers; cần build image với INSTALL_LOCAL_EMBEDDING=true.",
            )
        if not settings.embedding_model.strip():
            return CheckResult(
                "embedding",
                "fail",
                "EMBEDDING_MODEL_MISSING",
                "EMBEDDING_MODEL không được để trống khi dùng local embedding.",
            )
    return CheckResult("embedding", "ok", "EMBEDDING_CONFIG_OK", "Cấu hình embedding hợp lệ.")


def _check_ocr(settings: Settings) -> CheckResult:
    if not settings.ocr_enabled:
        return CheckResult(
            "ocr",
            "warn",
            "OCR_DISABLED",
            "OCR đang tắt; CV ảnh scan và PDF ảnh sẽ không trích xuất được.",
        )
    executable = shutil.which("tesseract")
    if not executable:
        return CheckResult(
            "ocr",
            "fail",
            "TESSERACT_NOT_FOUND",
            "Không tìm thấy lệnh tesseract trong môi trường chạy.",
        )
    try:
        completed = subprocess.run(
            [executable, "--list-langs"],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return CheckResult(
            "ocr",
            "fail",
            "TESSERACT_EXEC_FAILED",
            "Không thể kiểm tra danh sách ngôn ngữ của Tesseract.",
        )
    if completed.returncode != 0:
        return CheckResult(
            "ocr",
            "fail",
            "TESSERACT_EXEC_FAILED",
            "Tesseract trả lỗi khi kiểm tra danh sách ngôn ngữ.",
        )
    installed = {
        line.strip()
        for line in completed.stdout.splitlines()
        if line.strip() and not line.lower().startswith("list of available")
    }
    required = {lang.strip() for lang in settings.tesseract_langs.split("+") if lang.strip()}
    missing = sorted(required - installed)
    if missing:
        return CheckResult(
            "ocr",
            "fail",
            "TESSERACT_LANGS_MISSING",
            f"Thiếu gói ngôn ngữ Tesseract: {', '.join(missing)}.",
        )
    return CheckResult("ocr", "ok", "OCR_OK", "Tesseract OCR và gói ngôn ngữ đã sẵn sàng.")


def _is_weak_secret(value: str | None) -> bool:
    if value is None:
        return True
    stripped = value.strip()
    return not stripped or PLACEHOLDER_PREFIX.casefold() in stripped.casefold()


def _check_credentials(settings: Settings) -> CheckResult:
    if settings.app_env != "prod":
        return CheckResult(
            "credentials", "ok", "CREDENTIALS_DEV_OK", "Bỏ qua kiểm tra mật khẩu prod ở dev/test."
        )
    if _is_weak_secret(settings.secret_key.get_secret_value()):
        return CheckResult(
            "credentials",
            "fail",
            "SECRET_KEY_PLACEHOLDER",
            "SECRET_KEY trong production còn trống hoặc dùng giá trị mẫu THAY-BANG-.",
        )
    if _is_weak_secret(urlsplit(settings.database_url).password):
        return CheckResult(
            "credentials",
            "fail",
            "DATABASE_PASSWORD_WEAK",
            "DATABASE_URL trong production thiếu mật khẩu hoặc còn giá trị mẫu THAY-BANG-.",
        )
    if _is_weak_secret(urlsplit(settings.redis_url).password):
        return CheckResult(
            "credentials",
            "fail",
            "REDIS_PASSWORD_WEAK",
            "REDIS_URL trong production thiếu mật khẩu hoặc còn giá trị mẫu THAY-BANG-.",
        )
    if os.environ.get("TRUSTED_PROXY_IPS", "").strip() == "*":
        return CheckResult(
            "credentials",
            "fail",
            "TRUSTED_PROXY_WILDCARD",
            "Không được đặt TRUSTED_PROXY_IPS=* trong môi trường production.",
        )
    return CheckResult(
        "credentials",
        "ok",
        "CREDENTIALS_OK",
        "SECRET_KEY, mật khẩu database và Redis đã được cấu hình khác giá trị mẫu.",
    )


def _check_origin(settings: Settings) -> CheckResult:
    if settings.app_env != "prod":
        return CheckResult("origin", "ok", "ORIGIN_DEV_OK", "Cấu hình origin cho dev/test.")
    parsed = urlsplit(settings.frontend_origin.strip())
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or host in {
        "",
        "localhost",
        "127.0.0.1",
        "::1",
        "ats.example.com",
        "example.com",
    }:
        return CheckResult(
            "origin",
            "warn",
            "FRONTEND_ORIGIN_UNSAFE",
            "FRONTEND_ORIGIN trong production nên dùng HTTPS và tên miền triển khai thật.",
        )
    return CheckResult("origin", "ok", "ORIGIN_OK", "FRONTEND_ORIGIN production hợp lệ.")


def _check_storage(settings: Settings) -> CheckResult:
    if settings.storage_backend == "s3":
        if not settings.s3_bucket.strip():
            return CheckResult(
                "storage",
                "fail",
                "S3_BUCKET_MISSING",
                "Thiếu S3_BUCKET khi STORAGE_BACKEND=s3.",
            )
        has_access = bool(settings.s3_access_key.get_secret_value().strip())
        has_secret = bool(settings.s3_secret_key.get_secret_value().strip())
        if has_access != has_secret:
            return CheckResult(
                "storage",
                "fail",
                "S3_CREDENTIALS_MISMATCH",
                "Cần khai báo đủ S3_ACCESS_KEY và S3_SECRET_KEY "
                "(hoặc để trống cả hai khi dùng IAM role).",
            )
        return CheckResult("storage", "ok", "S3_CONFIG_OK", "Cấu hình S3 đã khai báo bucket.")
    target = settings.storage_local_dir
    probe = target if target.exists() else target.parent
    if not probe.exists() or not probe.is_dir() or not os.access(probe, os.W_OK):
        return CheckResult(
            "storage",
            "fail",
            "LOCAL_STORAGE_UNWRITABLE",
            "Thư mục lưu file cục bộ không tồn tại hoặc không có quyền ghi.",
        )
    return CheckResult("storage", "ok", "LOCAL_STORAGE_OK", "Thư mục lưu file cục bộ sẵn sàng ghi.")


def _check_smtp(settings: Settings) -> CheckResult:
    if settings.app_env != "prod":
        return CheckResult("smtp", "ok", "SMTP_DEV_OK", "Cấu hình SMTP cho môi trường dev/test.")
    host = settings.smtp_host.strip().lower()
    if not host or host in {
        "localhost",
        "127.0.0.1",
        "::1",
        "mailpit",
        "smtp.example.com",
        "example.com",
    }:
        return CheckResult(
            "smtp",
            "warn",
            "SMTP_LOCAL_IN_PROD",
            "SMTP_HOST đang trỏ cục bộ trong production; kiểm tra trước khi gửi email thật.",
        )
    if not settings.smtp_tls:
        return CheckResult(
            "smtp",
            "warn",
            "SMTP_TLS_DISABLED",
            "SMTP_TLS đang tắt trong môi trường production.",
        )
    return CheckResult("smtp", "ok", "SMTP_CONFIG_OK", "Cấu hình SMTP production hợp lệ.")


def _check_email_oauth(settings: Settings) -> CheckResult:
    smtp_oauth = settings.smtp_auth_mode != "password"
    imap_oauth = settings.imap_enabled and settings.imap_auth_mode != "password"
    if not smtp_oauth and not imap_oauth:
        return CheckResult(
            "email_oauth",
            "ok",
            "EMAIL_OAUTH_UNUSED",
            "Email đang dùng chế độ xác thực mật khẩu mặc định.",
        )
    smtp_cfg = resolve_oauth_config(settings, "smtp")
    imap_cfg = resolve_oauth_config(settings, "imap")
    if (
        {settings.smtp_auth_mode, settings.imap_auth_mode} == {"google_oauth2", "microsoft_oauth2"}
        and not smtp_cfg.dedicated
        and not imap_cfg.dedicated
    ):
        return CheckResult(
            "email_oauth",
            "fail",
            "EMAIL_OAUTH_PROVIDER_MISMATCH",
            (
                "Không thể dùng chung một bộ thông tin OAuth2 cho hai nhà cung cấp "
                "SMTP và IMAP khác nhau."
            ),
        )
    if smtp_oauth and (
        _is_weak_secret(smtp_cfg.client_id)
        or _is_weak_secret(smtp_cfg.client_secret)
        or _is_weak_secret(smtp_cfg.refresh_token)
    ):
        return CheckResult(
            "email_oauth",
            "fail",
            "EMAIL_OAUTH_CREDENTIALS_MISSING",
            "Thiếu hoặc còn giá trị mẫu THAY-BANG- cho thông tin OAuth2 SMTP.",
        )
    if imap_oauth and (
        _is_weak_secret(imap_cfg.client_id)
        or _is_weak_secret(imap_cfg.client_secret)
        or _is_weak_secret(imap_cfg.refresh_token)
    ):
        return CheckResult(
            "email_oauth",
            "fail",
            "EMAIL_OAUTH_CREDENTIALS_MISSING",
            "Thiếu hoặc còn giá trị mẫu THAY-BANG- cho thông tin OAuth2 IMAP.",
        )
    if smtp_oauth and not settings.smtp_user.strip():
        return CheckResult(
            "email_oauth",
            "fail",
            "SMTP_OAUTH_USER_MISSING",
            "Cần khai báo SMTP_USER khi bật chế độ SMTP OAuth2.",
        )
    if imap_oauth and not settings.imap_user.strip():
        return CheckResult(
            "email_oauth",
            "fail",
            "IMAP_OAUTH_USER_MISSING",
            "Cần khai báo IMAP_USER khi bật chế độ IMAP OAuth2.",
        )
    if smtp_oauth and not settings.smtp_tls:
        return CheckResult(
            "email_oauth",
            "fail" if settings.app_env == "prod" else "warn",
            "SMTP_OAUTH_TLS_REQUIRED",
            "Bắt buộc bật SMTP_TLS=true khi xác thực SMTP bằng OAuth2.",
        )
    return CheckResult(
        "email_oauth", "ok", "EMAIL_OAUTH_CONFIG_OK", "Cấu hình OAuth2 email hợp lệ."
    )


def _check_zalo_zns(settings: Settings) -> CheckResult:
    if not settings.zalo_zns_enabled:
        return CheckResult(
            "zalo_zns",
            "ok",
            "ZALO_ZNS_DISABLED",
            "Tính năng gửi tin Zalo ZNS đang tắt mặc định.",
        )
    if (
        _is_weak_secret(settings.zalo_oa_app_id)
        or _is_weak_secret(settings.zalo_oa_secret_key.get_secret_value())
        or _is_weak_secret(settings.zalo_oa_refresh_token.get_secret_value())
    ):
        return CheckResult(
            "zalo_zns",
            "fail",
            "ZALO_CREDENTIALS_MISSING",
            "Thiếu hoặc còn giá trị mẫu THAY-BANG- cho thông tin Zalo OA/ZNS.",
        )
    return CheckResult("zalo_zns", "ok", "ZALO_ZNS_CONFIG_OK", "Cấu hình Zalo ZNS hợp lệ.")


def _expected_alembic_heads() -> set[str]:
    config = AlembicConfig(str(BACKEND_ROOT / "alembic.ini"))
    return set(ScriptDirectory.from_config(config).get_heads())


def _check_database(settings: Settings) -> CheckResult:
    engine = build_engine(settings.database_url)
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
            extensions = {
                row[0]
                for row in conn.execute(
                    text("SELECT extname FROM pg_extension WHERE extname IN ('vector', 'unaccent')")
                )
            }
            if extensions != {"vector", "unaccent"}:
                return CheckResult(
                    "database",
                    "fail",
                    "DB_EXTENSIONS_MISSING",
                    "PostgreSQL thiếu extension bắt buộc (vector hoặc unaccent).",
                )
            current_revs = {
                row[0] for row in conn.execute(text("SELECT version_num FROM alembic_version"))
            }
            expected_heads = _expected_alembic_heads()
            if current_revs != expected_heads:
                return CheckResult(
                    "database",
                    "fail",
                    "MIGRATION_NOT_AT_HEAD",
                    "Schema database chưa ở bản Alembic mới nhất; cần chạy alembic upgrade head.",
                )
    except Exception:
        return CheckResult(
            "database",
            "fail",
            "DATABASE_UNAVAILABLE",
            "Không thể kết nối PostgreSQL hoặc đọc bảng alembic_version.",
        )
    finally:
        engine.dispose()
    return CheckResult(
        "database", "ok", "DATABASE_OK", "PostgreSQL, extension và migration đã ở bản mới nhất."
    )


def _check_redis(settings: Settings) -> CheckResult:
    try:
        with Redis.from_url(
            settings.redis_url,
            decode_responses=True,
            socket_connect_timeout=2,
            socket_timeout=2,
        ) as client:
            if client.ping() is not True:
                return CheckResult(
                    "redis", "fail", "REDIS_UNAVAILABLE", "Redis không phản hồi ping."
                )
    except Exception:
        return CheckResult("redis", "fail", "REDIS_UNAVAILABLE", "Không thể kết nối Redis.")
    if settings.app_env == "prod" and _is_weak_secret(urlsplit(settings.redis_url).password):
        return CheckResult(
            "redis",
            "fail",
            "REDIS_PASSWORD_WEAK",
            "REDIS_URL không có mật khẩu hoặc còn giá trị mẫu trong môi trường production.",
        )
    return CheckResult("redis", "ok", "REDIS_OK", "Kết nối Redis thành công.")


def run_preflight(settings: Settings, *, skip_live_deps: bool = False) -> list[CheckResult]:
    results = [
        _check_credentials(settings),
        _check_origin(settings),
        _check_llm(settings),
        _check_embedding(settings),
        _check_ocr(settings),
        _check_storage(settings),
        _check_smtp(settings),
        _check_email_oauth(settings),
        _check_zalo_zns(settings),
    ]
    if not skip_live_deps:
        results.append(_check_database(settings))
        results.append(_check_redis(settings))
    return results


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Kiểm tra sẵn sàng cấu hình và hạ tầng hr-ats trước khi chạy thật."
    )
    parser.add_argument(
        "--skip-live-deps",
        action="store_true",
        help="Chỉ kiểm tra cấu hình cục bộ, bỏ qua kết nối PostgreSQL và Redis.",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Trả mã lỗi 1 cả khi có cảnh báo (warn).",
    )
    args = parser.parse_args(argv)
    try:
        settings = Settings()
    except ValidationError:
        print(
            json.dumps(
                {
                    "status": "fail",
                    "checks": [
                        {
                            "name": "settings",
                            "status": "fail",
                            "code": "INVALID_SETTINGS",
                            "message": (
                                "Cấu hình môi trường chưa hợp lệ "
                                "(kiểm tra SECRET_KEY, URL, múi giờ)."
                            ),
                        }
                    ],
                },
                ensure_ascii=False,
            )
        )
        return 1

    results = run_preflight(settings, skip_live_deps=args.skip_live_deps)
    has_fail = any(item.status == "fail" for item in results)
    has_warn = any(item.status == "warn" for item in results)
    overall: CheckStatus = "fail" if has_fail else ("warn" if has_warn else "ok")
    print(
        json.dumps(
            {
                "status": overall,
                "app_env": settings.app_env,
                "checks": [asdict(item) for item in results],
            },
            ensure_ascii=False,
        )
    )
    if has_fail or (args.strict and has_warn):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
