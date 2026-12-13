"""T55: Offline unit tests for multi-model eval comparison, golden JSONL eval, and export guards."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from uuid import uuid4

import pytest
from hr_ats_ai.eval import run_bias_check, run_compare_eval, run_score_eval
from hr_ats_ai.eval.schemas import CVLabel, GoldenEvalCase, GoldenFeedbackSummary
from hr_ats_ai.llm import FakeLLM, _BaseLLM, _Completion
from hr_ats_ai.paths import SAMPLE_CVS_DIR
from pydantic import BaseModel

from app.scripts.export_golden_dataset import (
    _assign_split,
    _contains_residual_identity,
    _pseudo_id,
    _scrub_job_text,
    write_golden_jsonl,
)


class _DegradedMeteredLLM(_BaseLLM):
    """Offline stub simulating a paid model with token telemetry and intentional errors."""

    provider = "openai"
    model = "gpt-4o-mini-stub"

    def __init__(self) -> None:
        self._delegate = FakeLLM()

    def _generate(
        self, system: str, user: str, schema: type[BaseModel], temperature: float
    ) -> _Completion:
        base = self._delegate._generate(system, user, schema, temperature)
        data: Any = base.data
        if isinstance(data, dict) and "criteria" in data and data["criteria"]:
            # Intentionally flip the first criterion to create deterministic regressions vs FakeLLM.
            first = dict(data["criteria"][0])
            first["result"] = "not_met" if first.get("result") == "met" else "unknown"
            first["evidence"] = None if first["result"] == "unknown" else first.get("evidence")
            data = {**data, "criteria": [first, *data["criteria"][1:]]}
        return _Completion(data=data, input_tokens=1200, output_tokens=300)


def test_parse_model_spec_and_pricing_handle_ollama_tags_and_reject_invalid():
    fake = run_compare_eval.parse_model_spec("fake")
    assert (fake.provider, fake.model, fake.prompt_version) == ("fake", "fake-v1", 1)

    ollama = run_compare_eval.parse_model_spec("ollama/qwen2.5:7b@v2")
    assert (ollama.provider, ollama.model, ollama.prompt_version) == ("ollama", "qwen2.5:7b", 2)
    assert ollama.key == "ollama/qwen2.5:7b"
    assert ollama.label == "ollama/qwen2.5:7b@v2"

    pricing = run_compare_eval.parse_pricing_map(
        ["openai/gpt-4o-mini=0.15,0.60", "ollama/qwen2.5:7b=0,0"]
    )
    assert pricing["openai/gpt-4o-mini"] == (0.15, 0.60)
    assert pricing["ollama/qwen2.5:7b"] == (0.0, 0.0)

    for bad_spec in ("", "unknown/model", "openai", "openai/", "openai/bad model"):
        with pytest.raises(ValueError):
            run_compare_eval.parse_model_spec(bad_spec)

    for bad_price in ("openai/gpt-4o-mini", "openai/gpt-4o-mini=0.1", "openai/gpt-4o-mini=-1,0.5"):
        with pytest.raises(ValueError):
            run_compare_eval.parse_pricing_map([bad_price])


def test_run_comparison_synthetic_multi_variant_cost_latency_paired_and_no_pii(tmp_path: Path):
    specs = [
        run_compare_eval.ModelSpec(provider="fake", model="fake-v1", prompt_version=1),
        run_compare_eval.ModelSpec(
            provider="openai",
            model="gpt-4o-mini-stub",
            prompt_version=1,
            input_cost_per_1m_usd=0.15,
            output_cost_per_1m_usd=0.60,
        ),
    ]

    def factory(spec: run_compare_eval.ModelSpec):
        return FakeLLM() if spec.provider == "fake" else _DegradedMeteredLLM()

    payload, md_path, json_path = run_compare_eval.run_comparison(
        specs,
        data="synthetic",
        suite="all",
        limit=3,
        repeats=2,
        client_factory=factory,
        reports_dir=tmp_path,
    )

    assert md_path.exists()
    assert json_path.exists()
    assert payload["repeats"] == 2
    assert set(payload["suites"]) == {"parse", "score", "bias"}
    assert len(payload["variants"]) == 2

    base_v, cand_v = payload["variants"]
    assert base_v["telemetry"]["total_cost_usd"] == 0.0
    assert base_v["telemetry"]["llm_calls"] > 0
    assert base_v["telemetry"]["p95_latency_ms"] is not None

    assert cand_v["telemetry"]["input_tokens"] > 0
    assert cand_v["telemetry"]["output_tokens"] > 0
    assert cand_v["telemetry"]["total_cost_usd"] > 0.0
    assert cand_v["telemetry"]["cost_per_cv_usd"] > 0.0

    assert len(payload["paired_comparisons"]) == 1
    cmp_row = payload["paired_comparisons"][0]
    assert cmp_row["shared_cases"] == 15  # 3 CVs × 5 synthetic Jobs
    assert cmp_row["wins"] + cmp_row["losses"] + cmp_row["ties"] == 15

    md_text = md_path.read_text(encoding="utf-8")
    json_text = json_path.read_text(encoding="utf-8")
    assert "# Báo cáo so sánh nhiều mô hình AI" in md_text
    assert "UNKNOWN" in md_text
    assert "±" in md_text  # repeats=2 renders mean ± std

    # Privacy guarantee: no synthetic emails, phones, or bias swap names leak into reports.
    for p in sorted(SAMPLE_CVS_DIR.glob("cv_*.json"))[:3]:
        lbl = CVLabel.model_validate_json(p.read_text(encoding="utf-8"))
        assert lbl.email.lower() not in md_text.lower()
        assert lbl.email.lower() not in json_text.lower()
        assert lbl.phone.replace(" ", "") not in md_text.replace(" ", "")
        assert lbl.phone.replace(" ", "") not in json_text.replace(" ", "")
    for _, (_, names) in run_bias_check._NAMES.items():
        for swap_name in names:
            assert swap_name not in md_text
            assert swap_name not in json_text


def test_run_score_eval_and_compare_on_golden_jsonl_with_regression_gate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    cases = [
        GoldenEvalCase(
            case_id="case_000000000001",
            split="eval",
            job_ref="job_aaaaaaaaaaaa",
            job_title="Kỹ sư Backend Python",
            job_description="Phát triển API FastAPI và PostgreSQL.",
            must_have=["Python", "PostgreSQL"],
            nice_to_have=["Docker"],
            anonymized_cv_text=(
                "Chức danh: Backend Engineer\n"
                "Số năm kinh nghiệm: 4 năm\n"
                "Kỹ năng: Python, FastAPI, PostgreSQL, Docker.\n"
                + ("Kinh nghiệm xây dựng hệ thống API hiệu năng cao với Python. " * 6)
            ),
            expected_level="high",
            feedback=GoldenFeedbackSummary(
                total_votes=1, agree_count=1, disagree_count=0, stage="interview"
            ),
            baseline_ai_level="high",
            baseline_ai_score=90,
            baseline_ai_model="fake-v1",
            baseline_ai_prompt_version="score_cv/v1",
        ),
        GoldenEvalCase(
            case_id="case_000000000002",
            split="eval",
            job_ref="job_aaaaaaaaaaaa",
            job_title="Kỹ sư Backend Python",
            job_description="Phát triển API FastAPI và PostgreSQL.",
            must_have=["Python", "PostgreSQL"],
            nice_to_have=["Docker"],
            anonymized_cv_text=(
                "Chức danh: Chuyên viên Marketing\n"
                "Số năm kinh nghiệm: 3 năm\n"
                "Kỹ năng: SEO, Content, Facebook Ads, Google Analytics.\n"
                + ("Kinh nghiệm tối ưu chiến dịch truyền thông và nội dung số. " * 6)
            ),
            expected_level="insufficient",
            feedback=GoldenFeedbackSummary(
                total_votes=1,
                agree_count=0,
                disagree_count=1,
                stage="rejected",
                rejected_reason_code="missing_skills",
            ),
            baseline_ai_level="low",
            baseline_ai_score=20,
            baseline_ai_model="fake-v1",
            baseline_ai_prompt_version="score_cv/v1",
        ),
    ]
    jsonl_path = write_golden_jsonl(tmp_path / "golden-eval.jsonl", cases)

    monkeypatch.setattr(run_score_eval, "REPORTS_DIR", tmp_path)
    run_score_eval.main(["--provider", "fake", "--data", f"golden:{jsonl_path}"])
    score_reports = list(tmp_path.glob("*-score-*.md"))
    assert len(score_reports) == 1
    assert "case_000000000001" not in score_reports[0].read_text(encoding="utf-8") or (
        "precision@10" in score_reports[0].read_text(encoding="utf-8")
    )

    monkeypatch.setattr(run_compare_eval, "REPORTS_DIR", tmp_path)
    exit_ok = run_compare_eval.main(
        ["--spec", "fake", "--data", f"golden:{jsonl_path}", "--suite", "score"]
    )
    assert exit_ok == 0
    json_reports = list(tmp_path.glob("*-compare-*.json"))
    assert len(json_reports) == 1

    # Self-baseline passes regression gate cleanly.
    exit_gate_pass = run_compare_eval.main(
        [
            "--spec",
            "fake",
            "--data",
            f"golden:{jsonl_path}",
            "--baseline",
            str(json_reports[0]),
            "--max-kappa-drop",
            "0.05",
        ]
    )
    assert exit_gate_pass == 0

    # Artificially high baseline triggers exit code 2 (regression detected).
    strict_baseline = tmp_path / "higher-baseline.json"
    prior_data = json.loads(json_reports[0].read_text(encoding="utf-8"))
    prior_data["variants"][0]["score"]["kappa"] = 1.0
    strict_baseline.write_text(json.dumps(prior_data), encoding="utf-8")
    current_kappa = json.loads(json_reports[0].read_text(encoding="utf-8"))["variants"][0]["score"][
        "kappa"
    ]
    if current_kappa < 0.99:
        exit_gate_fail = run_compare_eval.main(
            [
                "--spec",
                "fake",
                "--data",
                f"golden:{jsonl_path}",
                "--baseline",
                str(strict_baseline),
                "--max-kappa-drop",
                "0.01",
            ]
        )
        assert exit_gate_fail == 2
    else:
        ok, msg = run_compare_eval.check_baseline_regression(
            {"variants": [{"score": {"kappa": 0.4}}]},
            strict_baseline,
            max_kappa_drop=0.05,
        )
        assert ok is False
        assert "Hồi quy" in msg


def test_export_golden_helpers_pseudonymization_split_and_residual_pii_guards():
    raw_id = uuid4()
    secret = "synthetic-test-secret-key-for-golden-hmac"
    p1 = _pseudo_id("case", raw_id, secret)
    p2 = _pseudo_id("case", raw_id, secret)
    assert p1 == p2
    assert p1.startswith("case_")
    assert str(raw_id) not in p1
    assert _assign_split(p1, 0.2) == _assign_split(p2, 0.2)
    assert _assign_split(p1, 0.0) == "eval"
    assert _assign_split(p1, 1.0) == "holdout"

    scrubbed = _scrub_job_text("Liên hệ hr@example.invalid hoặc 0912 345 678 để trao đổi JD.")
    assert "hr@example.invalid" not in scrubbed
    assert "0912" not in scrubbed

    assert _contains_residual_identity(
        "Kinh nghiệm 5 năm, email applicant@example.invalid",
        full_name="Nguyễn Văn Giả",
        email="applicant@example.invalid",
        phone=None,
    )
    assert _contains_residual_identity(
        "Liên hệ +84 912 345 678",
        full_name=None,
        email=None,
        phone="0912345678",
    )
    assert _contains_residual_identity(
        "Hồ sơ của nguyen van gia làm Backend",
        full_name="Nguyễn Văn Giả",
        email=None,
        phone=None,
    )
    assert not _contains_residual_identity(
        "Kỹ sư Backend 5 năm kinh nghiệm Python và PostgreSQL.",
        full_name="Nguyễn Văn Giả",
        email="applicant@example.invalid",
        phone="0912345678",
    )
