"""Regression guards for production Dockerfile, Compose, Caddy, backups, and CI."""

import re

from app.api.upload_parser import MAX_BATCH_BYTES
from app.core.config import REPO_ROOT, Settings
from app.main import create_app


def _read(relative_path: str) -> str:
    return (REPO_ROOT / relative_path).read_text(encoding="utf-8")


def test_healthcheck_urls_match_actual_fastapi_route() -> None:
    app = create_app(Settings(app_env="dev"))
    paths = set(app.openapi()["paths"])
    assert "/api/v1/health" in paths
    assert "/health" not in paths

    dockerfile = _read("src/backend/Dockerfile")
    compose_prod = _read("docker-compose.prod.yml")
    caddyfile = _read("caddy/Caddyfile")
    deploy_doc = _read("docs/deploy.md")

    assert "http://localhost:8000/api/v1/health" in dockerfile
    assert "http://localhost:8000/health'" not in dockerfile
    assert "http://localhost:8000/api/v1/health" in compose_prod
    assert "http://localhost:8000/health'" not in compose_prod
    assert "handle /api/v1/health" in caddyfile
    assert "handle /health " not in caddyfile
    assert "/api/v1/health" in deploy_doc


def test_caddy_allows_full_cv_batch_upload_and_bounds_other_routes() -> None:
    caddyfile = _read("caddy/Caddyfile")
    expected_mib = MAX_BATCH_BYTES // (1024 * 1024)
    assert expected_mib == 501
    assert "path /api/v1/cv-files" in caddyfile
    assert f"max_size {expected_mib}MiB" in caddyfile
    assert "max_size 20MiB" in caddyfile


def test_production_compose_hardening_volumes_and_embedding_build_arg() -> None:
    compose_prod = _read("docker-compose.prod.yml")
    dockerfile = _read("src/backend/Dockerfile")

    assert "ARG INSTALL_LOCAL_EMBEDDING=false" in dockerfile
    assert "--extra local-embedding" in dockerfile
    assert "INSTALL_LOCAL_EMBEDDING: ${INSTALL_LOCAL_EMBEDDING:-true}" in compose_prod

    # Persistent volumes for beat schedule and embedding weights
    for volume in ("db_data", "redis_data", "storage_data", "beat_data", "ai_models"):
        assert f"{volume}:" in compose_prod
    assert "ai_models:/app/src/ai/var/models" in compose_prod
    assert "beat_data:/app/src/backend/var/beat" in compose_prod

    # No wildcard proxy trust and Redis auth enabled
    assert '--forwarded-allow-ips\n      - "*"' not in compose_prod
    assert "TRUSTED_PROXY_IPS" in compose_prod
    assert "REDIS_PASSWORD" in compose_prod
    assert "--requirepass" in compose_prod
    assert "no-new-privileges:true" in compose_prod
    assert '"CMD-SHELL"' in compose_prod
    assert "celery -A app.workers.celery_app inspect ping" in compose_prod
    # Least privilege: db and web receive explicit environment variables, not full .env.prod
    db_block = compose_prod.split("\n  db:\n", 1)[1].split("\n  # ── Redis", 1)[0]
    web_block = compose_prod.split("\n  web:\n", 1)[1].split("\n  # ── Caddy", 1)[0]
    assert "env_file:" not in db_block
    assert "env_file:" not in web_block
    assert (REPO_ROOT / "src" / ".dockerignore").is_file()


def test_env_prod_example_parses_safely_and_avoids_fake_or_stale_model_ids(
    tmp_path, monkeypatch
) -> None:
    raw = _read(".env.prod.example")
    assert "REDIS_PASSWORD=" in raw
    assert "INSTALL_LOCAL_EMBEDDING=true" in raw
    assert "TRUSTED_PROXY_IPS=" in raw
    assert "claude-haiku-5-5" not in raw
    assert "LLM_PROVIDER=fake" not in raw
    assert "EMBEDDING_PROVIDER=fake" not in raw

    for var in (
        "APP_ENV",
        "SECRET_KEY",
        "DATABASE_URL",
        "REDIS_URL",
        "LLM_PROVIDER",
        "LLM_MODEL",
        "EMBEDDING_PROVIDER",
        "EMBEDDING_MODEL",
        "EMBEDDING_DIM",
    ):
        monkeypatch.delenv(var, raising=False)

    # Substituting required production placeholders must produce valid Settings
    materialized = (
        raw.replace(
            "THAY-BANG-KEY-NGAU-NHIEN-DAI-32-BYTES",
            "synthetic-production-signing-key-32-plus-bytes",
        )
        .replace("THAY-BANG-MAT-KHAU-MANH", "synthetic-db-password-16plus")
        .replace("THAY-BANG-MAT-KHAU-REDIS-MANH", "synthetic-redis-password-16plus")
        .replace("THAY-BANG-MODEL-ID-DUOC-DUYET", "approved-model-v1")
    )
    env_file = tmp_path / ".env.prod.test"
    env_file.write_text(materialized, encoding="utf-8")
    settings = Settings(_env_file=env_file)
    assert settings.app_env == "prod"
    assert settings.llm_provider == "anthropic"
    assert settings.embedding_provider == "local"
    assert settings.embedding_dim == 1024
    assert settings.tz == "Asia/Ho_Chi_Minh"


def test_storage_backup_and_restore_scripts_have_safety_guards() -> None:
    backup = _read("src/backend/scripts/backup/backup-storage.sh")
    restore = _read("src/backend/scripts/backup/restore-storage.sh")

    for script in (backup, restore):
        assert script.startswith("#!/usr/bin/env bash\n")
        assert "\r\n" not in script
        assert "set -euo pipefail" in script

    assert "tar --force-local -czf" in backup
    assert "umask 077" in backup
    assert "tar --force-local -tzf" in restore
    assert "tar --force-local -tvzf" in restore
    assert "umask 077" in restore
    assert "--no-same-owner" in restore
    assert "--no-same-permissions" in restore
    assert "grep -Ev '^[-d]'" in restore


def test_prod_settings_rejects_committed_placeholder_secret_key() -> None:
    import pytest
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            app_env="prod",
            secret_key="THAY-BANG-KEY-NGAU-NHIEN-DAI-32-BYTES",
        )


def test_ci_runs_all_n8n_contract_tests() -> None:
    ci = _read(".github/workflows/ci.yml")
    assert "permissions:\n  contents: read" in ci
    assert "timeout-minutes: 25" in ci
    assert "automation/n8n/tests/calendar.test.cjs" in ci
    assert "automation/n8n/tests/report.test.cjs" in ci
    assert re.search(r"calendar\.test\.cjs\s+.*report\.test\.cjs", ci)
