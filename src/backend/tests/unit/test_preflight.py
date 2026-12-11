"""Unit tests for production/staging preflight CLI without leaking secrets."""

import json
import subprocess
from types import SimpleNamespace

from app.core.config import Settings
from app.scripts import preflight


def _prod_settings(tmp_path, **overrides) -> Settings:
    storage_dir = tmp_path / "storage"
    storage_dir.mkdir(exist_ok=True)
    defaults = {
        "app_env": "prod",
        "secret_key": "synthetic-production-secret-key-at-least-32-bytes",
        "llm_provider": "anthropic",
        "llm_model": "approved-model-v1",
        "anthropic_api_key": "synthetic-anthropic-secret-marker",
        "embedding_provider": "local",
        "embedding_model": "BAAI/bge-m3",
        "storage_backend": "local",
        "storage_local_dir": storage_dir,
        "smtp_host": "smtp.example.invalid",
        "smtp_tls": True,
        "frontend_origin": "https://ats.example.invalid",
        "redis_url": "redis://:synthetic-redis-secret-marker@localhost:6379/0",
        "database_url": "postgresql+psycopg://hr:synthetic-db-secret-marker@localhost:5432/hr_ats",
    }
    defaults.update(overrides)
    return Settings(_env_file=None, **defaults)


def _mock_tesseract_ok(monkeypatch) -> None:
    monkeypatch.setattr(preflight.shutil, "which", lambda _cmd: "/usr/bin/tesseract")
    monkeypatch.setattr(
        preflight.subprocess,
        "run",
        lambda *_a, **_kw: subprocess.CompletedProcess(
            args=["tesseract", "--list-langs"],
            returncode=0,
            stdout="List of available languages (2):\neng\nvie\n",
            stderr="",
        ),
    )


def test_preflight_passes_clean_production_config_skip_live(monkeypatch, tmp_path) -> None:
    _mock_tesseract_ok(monkeypatch)
    monkeypatch.setattr(preflight.importlib.util, "find_spec", lambda _name: object())
    settings = _prod_settings(tmp_path)

    results = preflight.run_preflight(settings, skip_live_deps=True)
    assert all(item.status == "ok" for item in results)
    assert {item.name for item in results} == {
        "credentials",
        "origin",
        "llm",
        "embedding",
        "ocr",
        "storage",
        "smtp",
        "email_oauth",
        "zalo_zns",
    }


def test_preflight_blocks_placeholder_and_empty_prod_credentials(monkeypatch, tmp_path) -> None:
    _mock_tesseract_ok(monkeypatch)
    monkeypatch.setattr(preflight.importlib.util, "find_spec", lambda _name: object())

    weak_db = _prod_settings(
        tmp_path,
        database_url="postgresql+psycopg://hr:THAY-BANG-MAT-KHAU-MANH@localhost:5432/hr_ats",
    )
    res_db = {r.name: r for r in preflight.run_preflight(weak_db, skip_live_deps=True)}
    assert res_db["credentials"].status == "fail"
    assert res_db["credentials"].code == "DATABASE_PASSWORD_WEAK"

    empty_redis = _prod_settings(tmp_path, redis_url="redis://:@localhost:6379/0")
    res_redis = {r.name: r for r in preflight.run_preflight(empty_redis, skip_live_deps=True)}
    assert res_redis["credentials"].status == "fail"
    assert res_redis["credentials"].code == "REDIS_PASSWORD_WEAK"

    monkeypatch.setenv("TRUSTED_PROXY_IPS", "*")
    res_proxy = {
        r.name: r for r in preflight.run_preflight(_prod_settings(tmp_path), skip_live_deps=True)
    }
    assert res_proxy["credentials"].status == "fail"
    assert res_proxy["credentials"].code == "TRUSTED_PROXY_WILDCARD"
    monkeypatch.delenv("TRUSTED_PROXY_IPS", raising=False)

    bad_s3 = _prod_settings(
        tmp_path,
        storage_backend="s3",
        s3_bucket="synthetic-bucket",
        s3_access_key="synthetic-key-only",
        s3_secret_key="",
        smtp_host="smtp.example.com",
        frontend_origin="http://localhost:3000",
    )
    res_misc = {r.name: r for r in preflight.run_preflight(bad_s3, skip_live_deps=True)}
    assert res_misc["storage"].code == "S3_CREDENTIALS_MISMATCH"
    assert res_misc["smtp"].status == "warn"
    assert res_misc["origin"].status == "warn"


def test_preflight_blocks_fake_providers_and_placeholder_model_in_prod(
    monkeypatch, tmp_path
) -> None:
    _mock_tesseract_ok(monkeypatch)
    monkeypatch.setattr(preflight.importlib.util, "find_spec", lambda _name: None)

    fake_settings = _prod_settings(tmp_path, llm_provider="fake", embedding_provider="fake")
    results = {r.name: r for r in preflight.run_preflight(fake_settings, skip_live_deps=True)}
    assert results["llm"].status == "fail"
    assert results["llm"].code == "PROD_FAKE_LLM"
    assert results["embedding"].status == "fail"
    assert results["embedding"].code == "PROD_FAKE_EMBEDDING"

    placeholder = _prod_settings(tmp_path, llm_model="THAY-BANG-MODEL-ID-DUOC-DUYET")
    results2 = {r.name: r for r in preflight.run_preflight(placeholder, skip_live_deps=True)}
    assert results2["llm"].status == "fail"
    assert results2["llm"].code == "LLM_MODEL_PLACEHOLDER"
    assert results2["embedding"].status == "fail"
    assert results2["embedding"].code == "LOCAL_EMBEDDING_MISSING_DEP"


def test_preflight_detects_missing_tesseract_and_missing_language(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(preflight.importlib.util, "find_spec", lambda _name: object())
    settings = _prod_settings(tmp_path)

    monkeypatch.setattr(preflight.shutil, "which", lambda _cmd: None)
    res_missing = {r.name: r for r in preflight.run_preflight(settings, skip_live_deps=True)}
    assert res_missing["ocr"].status == "fail"
    assert res_missing["ocr"].code == "TESSERACT_NOT_FOUND"

    monkeypatch.setattr(preflight.shutil, "which", lambda _cmd: "/usr/bin/tesseract")
    monkeypatch.setattr(
        preflight.subprocess,
        "run",
        lambda *_a, **_kw: subprocess.CompletedProcess(
            args=["tesseract", "--list-langs"],
            returncode=0,
            stdout="List of available languages (1):\neng\n",
            stderr="",
        ),
    )
    res_lang = {r.name: r for r in preflight.run_preflight(settings, skip_live_deps=True)}
    assert res_lang["ocr"].status == "fail"
    assert res_lang["ocr"].code == "TESSERACT_LANGS_MISSING"
    assert "vie" in res_lang["ocr"].message


def test_preflight_database_checks_extensions_and_alembic_head(monkeypatch, tmp_path) -> None:
    settings = _prod_settings(tmp_path)
    monkeypatch.setattr(preflight, "_expected_alembic_heads", lambda: {"0017_report_approvals"})

    class FakeConn:
        def __init__(self, exts, revs):
            self.exts = exts
            self.revs = revs

        def __enter__(self):
            return self

        def __exit__(self, *_a):
            return False

        def execute(self, statement):
            sql = str(statement)
            if "pg_extension" in sql:
                return [(ext,) for ext in self.exts]
            if "alembic_version" in sql:
                return [(rev,) for rev in self.revs]
            return [(1,)]

    class FakeEngine:
        def __init__(self, exts, revs):
            self.exts = exts
            self.revs = revs
            self.disposed = False

        def connect(self):
            return FakeConn(self.exts, self.revs)

        def dispose(self):
            self.disposed = True

    engine_ok = FakeEngine(["vector", "unaccent"], ["0017_report_approvals"])
    monkeypatch.setattr(preflight, "build_engine", lambda _url: engine_ok)
    assert preflight._check_database(settings).status == "ok"
    assert engine_ok.disposed

    engine_old = FakeEngine(["vector", "unaccent"], ["0016_prev"])
    monkeypatch.setattr(preflight, "build_engine", lambda _url: engine_old)
    old_res = preflight._check_database(settings)
    assert old_res.status == "fail"
    assert old_res.code == "MIGRATION_NOT_AT_HEAD"

    engine_no_ext = FakeEngine(["vector"], ["0017_report_approvals"])
    monkeypatch.setattr(preflight, "build_engine", lambda _url: engine_no_ext)
    ext_res = preflight._check_database(settings)
    assert ext_res.status == "fail"
    assert ext_res.code == "DB_EXTENSIONS_MISSING"


def test_preflight_cli_never_leaks_secrets_and_honors_strict(monkeypatch, tmp_path, capsys) -> None:
    _mock_tesseract_ok(monkeypatch)
    monkeypatch.setattr(preflight.importlib.util, "find_spec", lambda _name: object())
    warn_settings = _prod_settings(tmp_path, smtp_tls=False)
    monkeypatch.setattr(preflight, "Settings", lambda: warn_settings)

    # Mock redis failure with sensitive text in exception to ensure zero leakage
    class BoomRedis:
        def __enter__(self):
            raise RuntimeError(
                "redis://:synthetic-redis-secret-marker@localhost failed "
                "with synthetic-anthropic-secret-marker"
            )

        def __exit__(self, *_a):
            return False

    monkeypatch.setattr(preflight.Redis, "from_url", lambda *_a, **_kw: BoomRedis())
    monkeypatch.setattr(
        preflight,
        "build_engine",
        lambda _url: SimpleNamespace(
            connect=lambda: (_ for _ in ()).throw(
                RuntimeError("synthetic-db-secret-marker connection failed")
            ),
            dispose=lambda: None,
        ),
    )

    exit_code = preflight.main([])
    output = capsys.readouterr().out
    assert exit_code == 1
    payload = json.loads(output)
    assert payload["status"] == "fail"
    for secret in (
        "synthetic-production-secret-key",
        "synthetic-anthropic-secret-marker",
        "synthetic-redis-secret-marker",
        "synthetic-db-secret-marker",
    ):
        assert secret not in output

    # With --skip-live-deps, smtp_tls=False is warn -> 0 normally, 1 with --strict
    assert preflight.main(["--skip-live-deps"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "warn"
    assert preflight.main(["--skip-live-deps", "--strict"]) == 1
    assert json.loads(capsys.readouterr().out)["status"] == "warn"
