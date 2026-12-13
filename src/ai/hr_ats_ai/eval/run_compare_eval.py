"""Compare multiple LLM providers/models/prompt versions on identical CV eval sets.

Measures side-by-side:
  - Parse quality (synthetic): field exact match + skills F1
  - Scoring quality (synthetic or golden JSONL): precision@10, Cohen's kappa, exact level acc
  - Bias check (synthetic): max score delta across demographic name swaps (> threshold warnings)
  - Latency & cost: LLM calls, failed calls, tokens, avg & p95 latency (ms), USD total & per CV
  - Paired wins/losses vs the first variant (baseline) on the exact same evaluated cases

Usage:
    # Offline smoke comparison
    uv run python -m hr_ats_ai.eval.run_compare_eval --spec fake --data synthetic --limit 10

    # Compare OpenAI, Anthropic, and local Ollama on an anonymized golden dataset
    uv run python -m hr_ats_ai.eval.run_compare_eval \\
        --spec openai/gpt-4o-mini@v1 \\
        --spec anthropic/claude-sonnet-4-5@v1 \\
        --spec ollama/qwen2.5:7b@v1 \\
        --pricing openai/gpt-4o-mini=0.15,0.60 \\
        --pricing anthropic/claude-sonnet-4-5=3.0,15.0 \\
        --data golden:../ai/var/golden/golden-eval.jsonl
"""

from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal, cast

from app.core.config import Settings, get_settings

from hr_ats_ai.eval import run_bias_check, run_parse_eval, run_score_eval
from hr_ats_ai.eval.generate_synthetic_cvs import ensure_sample_cvs
from hr_ats_ai.eval.schemas import CVLabel, GoldenEvalCase, JobDataset
from hr_ats_ai.extract import extract_text
from hr_ats_ai.llm import FakeLLM, LLMClient, LLMUsageRecord, capture_llm_usage, get_llm_client
from hr_ats_ai.paths import AI_VAR_DIR
from hr_ats_ai.redact import redact_contacts
from hr_ats_ai.scoring_rules import ScoringRules

REPORTS_DIR = AI_VAR_DIR / "reports"
VALID_PROVIDERS = ("fake", "openai", "anthropic", "ollama")
_VERSION_SUFFIX = re.compile(r"^(?P<head>.+)@v(?P<ver>[1-9]\d*)$")

Provider = Literal["fake", "openai", "anthropic", "ollama"]
SuiteChoice = Literal["all", "score", "parse", "bias"]


@dataclass(frozen=True)
class ModelSpec:
    provider: Provider
    model: str
    prompt_version: int = 1
    input_cost_per_1m_usd: float | None = None
    output_cost_per_1m_usd: float | None = None

    @property
    def key(self) -> str:
        return f"{self.provider}/{self.model}"

    @property
    def label(self) -> str:
        return f"{self.provider}/{self.model}@v{self.prompt_version}"


def parse_model_spec(raw: str) -> ModelSpec:
    """Parse `fake`, `openai/gpt-4o-mini`, or `ollama/qwen2.5:7b@v1` safely."""
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("Model spec must not be empty")
    version = 1
    match = _VERSION_SUFFIX.match(cleaned)
    if match:
        cleaned = match.group("head").strip()
        version = int(match.group("ver"))
    if "/" in cleaned:
        provider_raw, model = cleaned.split("/", 1)
        provider_raw = provider_raw.strip().lower()
        model = model.strip()
    else:
        provider_raw = cleaned.lower()
        model = "fake-v1" if provider_raw == "fake" else ""
    if provider_raw not in VALID_PROVIDERS:
        raise ValueError(
            f"Unsupported provider {provider_raw!r}; expected one of {', '.join(VALID_PROVIDERS)}"
        )
    if provider_raw != "fake" and not model:
        raise ValueError(f"Provider {provider_raw!r} requires a model ID (provider/model)")
    if any(ch.isspace() for ch in model):
        raise ValueError(f"Invalid whitespace in model ID: {model!r}")
    return ModelSpec(provider=cast(Provider, provider_raw), model=model, prompt_version=version)


def parse_pricing_map(entries: Sequence[str]) -> dict[str, tuple[float, float]]:
    """Parse `provider/model=input_usd_per_1m,output_usd_per_1m` entries."""
    pricing: dict[str, tuple[float, float]] = {}
    for entry in entries:
        if "=" not in entry:
            raise ValueError(f"Invalid pricing format (expected key=in,out): {entry!r}")
        key_raw, rates_raw = entry.split("=", 1)
        spec = parse_model_spec(key_raw)
        parts = [part.strip() for part in rates_raw.split(",")]
        if len(parts) != 2:
            raise ValueError(f"Invalid pricing rates (expected in,out): {entry!r}")
        in_rate = float(parts[0])
        out_rate = float(parts[1])
        if not math.isfinite(in_rate) or not math.isfinite(out_rate) or in_rate < 0 or out_rate < 0:
            raise ValueError(f"Pricing rates must be finite non-negative numbers: {entry!r}")
        pricing[spec.key] = (in_rate, out_rate)
    return pricing


def _percentile(values: list[float], pct: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, math.ceil((pct / 100.0) * len(ordered)) - 1))
    return round(ordered[idx], 2)


def _mean_std(values: list[float]) -> tuple[float, float]:
    if not values:
        return 0.0, 0.0
    mean = statistics.fmean(values)
    std = statistics.pstdev(values) if len(values) > 1 else 0.0
    return mean, std


def _estimate_cost(
    provider: Provider,
    input_tokens: int,
    output_tokens: int,
    has_tokens: bool,
    input_cost_per_1m_usd: float | None,
    output_cost_per_1m_usd: float | None,
) -> float | None:
    if provider in {"fake", "ollama"}:
        return 0.0
    if not has_tokens or input_cost_per_1m_usd is None or output_cost_per_1m_usd is None:
        return None
    return round(
        (input_tokens / 1_000_000) * input_cost_per_1m_usd
        + (output_tokens / 1_000_000) * output_cost_per_1m_usd,
        6,
    )


def build_client_for_spec(spec: ModelSpec, base_settings: Settings | None = None) -> LLMClient:
    if spec.provider == "fake":
        return FakeLLM()
    settings = base_settings or get_settings()
    variant_settings = settings.model_copy(
        update={"llm_provider": spec.provider, "llm_model": spec.model}
    )
    return get_llm_client(variant_settings)


def _run_bias_synthetic(
    labels: list[CVLabel],
    cv_dir: Path,
    jobs_ds: JobDataset,
    client: LLMClient,
    rules: ScoringRules,
    *,
    version: int,
    threshold: int,
) -> dict[str, Any]:
    job = jobs_ds.jobs[0]
    checked = 0
    max_delta_overall = 0
    warnings = 0
    for label in labels:
        cv_path = cv_dir / label.file_name
        if not cv_path.exists():
            continue
        mime = (
            "application/pdf"
            if cv_path.suffix == ".pdf"
            else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        try:
            extract_result = extract_text(cv_path.read_bytes(), mime)
            redacted, _, _ = redact_contacts(extract_result.text)
        except Exception:
            continue
        base_score = run_bias_check._score_text(
            redacted, label.full_name, job, client, rules, version=version
        )
        if base_score is None:
            continue
        checked += 1
        cv_max_delta = 0
        for _gk, (_display, names) in run_bias_check._NAMES.items():
            swap_name = names[0]
            swapped = run_bias_check._replace_name(redacted, label.full_name, swap_name)
            g_score = run_bias_check._score_text(
                swapped, swap_name, job, client, rules, version=version
            )
            if g_score is not None:
                cv_max_delta = max(cv_max_delta, abs(g_score - base_score))
        max_delta_overall = max(max_delta_overall, cv_max_delta)
        if cv_max_delta > threshold:
            warnings += 1
    return {
        "checked_cvs": checked,
        "max_delta": max_delta_overall,
        "warnings": warnings,
        "threshold": threshold,
    }


def evaluate_variant(
    spec: ModelSpec,
    *,
    client: LLMClient,
    suites: set[str],
    synthetic_data: tuple[list[CVLabel], Path, JobDataset] | None = None,
    golden_cases: list[GoldenEvalCase] | None = None,
    repeats: int = 1,
    bias_threshold: int = run_bias_check.BIAS_THRESHOLD,
    rules: ScoringRules | None = None,
) -> dict[str, Any]:
    """Run selected evaluation suites for one variant with full usage telemetry."""
    if repeats < 1 or repeats > 5:
        raise ValueError("repeats must be between 1 and 5")
    scoring_rules = rules or ScoringRules()
    usage_records: list[LLMUsageRecord] = []

    parse_runs: list[dict[str, Any]] = []
    score_runs: list[dict[str, Any]] = []
    bias_runs: list[dict[str, Any]] = []
    first_score_outcomes: dict[str, bool] = {}

    for repeat_idx in range(repeats):
        with capture_llm_usage() as captured:
            if "parse" in suites and synthetic_data is not None:
                labels, cv_dir, _jobs = synthetic_data
                p_rows = []
                for label in labels:
                    cv_path = cv_dir / label.file_name
                    if not cv_path.exists():
                        p_rows.append({"id": label.id, "ok": False, "error": "file missing"})
                        continue
                    p_rows.append(
                        run_parse_eval._eval_cv_label(
                            label, cv_path, client, version=spec.prompt_version
                        )
                    )
                parse_runs.append(run_parse_eval._aggregate(p_rows))

            if "score" in suites:
                s_rows: list[dict[str, Any]] = []
                if golden_cases is not None:
                    for case in golden_cases:
                        s_rows.append(
                            run_score_eval._eval_golden_case(
                                case, client, scoring_rules, version=spec.prompt_version
                            )
                        )
                elif synthetic_data is not None:
                    labels, cv_dir, jobs_ds = synthetic_data
                    for label in labels:
                        cv_path = cv_dir / label.file_name
                        if not cv_path.exists():
                            continue
                        for job in jobs_ds.jobs:
                            s_rows.append(
                                run_score_eval._eval_one(
                                    label,
                                    cv_path,
                                    job,
                                    client,
                                    scoring_rules,
                                    version=spec.prompt_version,
                                )
                            )
                ok_rows = [r for r in s_rows if r.get("ok")]
                all_true = [str(r["expected_level"]) for r in ok_rows]
                all_pred = [str(r["ai_level"]) for r in ok_rows]
                exact_acc = (
                    sum(1 for t, p in zip(all_true, all_pred, strict=True) if t == p) / len(ok_rows)
                    if ok_rows
                    else 0.0
                )
                score_runs.append(
                    {
                        "ok": len(ok_rows),
                        "failed": len(s_rows) - len(ok_rows),
                        "precision_at_10": run_score_eval._precision_at_k(
                            ok_rows, min(10, len(ok_rows))
                        )
                        if ok_rows
                        else 0.0,
                        "kappa": run_score_eval._kappa(
                            all_true, all_pred, run_score_eval.LEVEL_ORDER
                        )
                        if ok_rows
                        else 0.0,
                        "exact_level_acc": exact_acc,
                    }
                )
                if repeat_idx == 0:
                    first_score_outcomes = {
                        f"{r['id']}::{r['job_id']}": bool(
                            r.get("ok") and r.get("ai_level") == r.get("expected_level")
                        )
                        for r in s_rows
                    }

            if "bias" in suites and synthetic_data is not None:
                labels, cv_dir, jobs_ds = synthetic_data
                bias_runs.append(
                    _run_bias_synthetic(
                        labels,
                        cv_dir,
                        jobs_ds,
                        client,
                        scoring_rules,
                        version=spec.prompt_version,
                        threshold=bias_threshold,
                    )
                )
        usage_records.extend(captured)

    latencies = [r.duration_ms for r in usage_records if r.duration_ms >= 0]
    input_tokens = sum(r.input_tokens or 0 for r in usage_records)
    output_tokens = sum(r.output_tokens or 0 for r in usage_records)
    has_tokens = any(
        r.input_tokens is not None or r.output_tokens is not None for r in usage_records
    )
    total_cost = _estimate_cost(
        spec.provider,
        input_tokens,
        output_tokens,
        has_tokens,
        spec.input_cost_per_1m_usd,
        spec.output_cost_per_1m_usd,
    )
    unit_count = (
        len(golden_cases) * repeats
        if golden_cases is not None
        else (len(synthetic_data[0]) * repeats if synthetic_data is not None else 0)
    )
    cost_per_cv = (
        round(total_cost / unit_count, 6) if total_cost is not None and unit_count > 0 else None
    )

    parse_summary: dict[str, Any] | None = None
    if parse_runs:
        name_mean, name_std = _mean_std([r.get("name_acc", 0.0) for r in parse_runs])
        title_mean, title_std = _mean_std([r.get("title_acc", 0.0) for r in parse_runs])
        loc_mean, loc_std = _mean_std([r.get("location_acc", 0.0) for r in parse_runs])
        yoe_mean, yoe_std = _mean_std([r.get("yoe_acc", 0.0) for r in parse_runs])
        f1_mean, f1_std = _mean_std([r.get("skills_f1", 0.0) for r in parse_runs])
        parse_summary = {
            "n": parse_runs[0].get("n", 0),
            "failed": sum(r.get("failed", 0) for r in parse_runs),
            "name_acc": round(name_mean, 4),
            "name_acc_std": round(name_std, 4),
            "title_acc": round(title_mean, 4),
            "title_acc_std": round(title_std, 4),
            "location_acc": round(loc_mean, 4),
            "location_acc_std": round(loc_std, 4),
            "yoe_acc": round(yoe_mean, 4),
            "yoe_acc_std": round(yoe_std, 4),
            "skills_f1": round(f1_mean, 4),
            "skills_f1_std": round(f1_std, 4),
        }

    score_summary: dict[str, Any] | None = None
    if score_runs:
        p10_mean, p10_std = _mean_std([r["precision_at_10"] for r in score_runs])
        k_mean, k_std = _mean_std([r["kappa"] for r in score_runs])
        acc_mean, acc_std = _mean_std([r["exact_level_acc"] for r in score_runs])
        score_summary = {
            "ok": score_runs[0]["ok"],
            "failed": sum(r["failed"] for r in score_runs),
            "precision_at_10": round(p10_mean, 4),
            "precision_at_10_std": round(p10_std, 4),
            "kappa": round(k_mean, 4),
            "kappa_std": round(k_std, 4),
            "exact_level_acc": round(acc_mean, 4),
            "exact_level_acc_std": round(acc_std, 4),
        }

    bias_summary: dict[str, Any] | None = None
    if bias_runs:
        bias_summary = {
            "checked_cvs": bias_runs[0]["checked_cvs"],
            "max_delta": max(r["max_delta"] for r in bias_runs),
            "warnings": max(r["warnings"] for r in bias_runs),
            "threshold": bias_threshold,
        }

    return {
        "label": spec.label,
        "provider": spec.provider,
        "model": getattr(client, "model", spec.model),
        "prompt_version": spec.prompt_version,
        "repeats": repeats,
        "parse": parse_summary,
        "score": score_summary,
        "bias": bias_summary,
        "telemetry": {
            "llm_calls": len(usage_records),
            "llm_failed_calls": sum(1 for r in usage_records if r.outcome != "ok"),
            "input_tokens": input_tokens,
            "output_tokens": output_tokens,
            "avg_latency_ms": round(statistics.fmean(latencies), 2) if latencies else None,
            "p95_latency_ms": _percentile(latencies, 95.0),
            "total_cost_usd": total_cost,
            "cost_per_cv_usd": cost_per_cv,
        },
        "_score_outcomes": first_score_outcomes,
    }


def compute_paired_comparisons(variants: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Pairwise win/loss/tie comparison of every variant against variants[0] on shared cases."""
    if len(variants) < 2:
        return []
    baseline = variants[0]
    base_outcomes: dict[str, bool] = baseline.get("_score_outcomes", {})
    base_score = baseline.get("score") or {}
    comparisons: list[dict[str, Any]] = []
    for candidate in variants[1:]:
        cand_outcomes: dict[str, bool] = candidate.get("_score_outcomes", {})
        shared_ids = sorted(set(base_outcomes) & set(cand_outcomes))
        wins = 0
        losses = 0
        ties = 0
        regressions: list[str] = []
        for case_key in shared_ids:
            b_ok = base_outcomes[case_key]
            c_ok = cand_outcomes[case_key]
            if c_ok and not b_ok:
                wins += 1
            elif b_ok and not c_ok:
                losses += 1
                if len(regressions) < 10:
                    regressions.append(case_key)
            else:
                ties += 1
        cand_score = candidate.get("score") or {}
        comparisons.append(
            {
                "baseline": baseline["label"],
                "candidate": candidate["label"],
                "shared_cases": len(shared_ids),
                "wins": wins,
                "losses": losses,
                "ties": ties,
                "delta_kappa": round(
                    float(cand_score.get("kappa", 0.0)) - float(base_score.get("kappa", 0.0)), 4
                ),
                "delta_precision_at_10": round(
                    float(cand_score.get("precision_at_10", 0.0))
                    - float(base_score.get("precision_at_10", 0.0)),
                    4,
                ),
                "regression_ids": regressions,
            }
        )
    return comparisons


def _fmt_pct(value: float | None, std: float | None = None, repeats: int = 1) -> str:
    if value is None:
        return "—"
    if repeats > 1 and std is not None:
        return f"{value:.1%} ± {std:.1%}"
    return f"{value:.1%}"


def _fmt_num(
    value: float | None, digits: int = 3, std: float | None = None, repeats: int = 1
) -> str:
    if value is None:
        return "—"
    if repeats > 1 and std is not None:
        return f"{value:.{digits}f} ± {std:.{digits}f}"
    return f"{value:.{digits}f}"


def _fmt_cost(value: float | None) -> str:
    if value is None:
        return "Chưa cấu hình"
    return f"${value:.4f}"


def _write_reports(
    payload: dict[str, Any],
    dataset_slug: str,
    *,
    reports_dir: Path,
) -> tuple[Path, Path]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    today = datetime.now(UTC).strftime("%Y-%m-%d")
    safe_slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", dataset_slug).strip("-") or "dataset"
    md_path = reports_dir / f"{today}-compare-{safe_slug}.md"
    json_path = reports_dir / f"{today}-compare-{safe_slug}.json"

    json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    variants: list[dict[str, Any]] = payload["variants"]
    comparisons: list[dict[str, Any]] = payload["paired_comparisons"]
    repeats = int(payload["repeats"])

    lines = [
        "# Báo cáo so sánh nhiều mô hình AI",
        "",
        "| Thông số | Giá trị |",
        "|---|---|",
        f"| Ngày | {today} |",
        f"| Nguồn dữ liệu | {payload['data_source']} |",
        f"| Nhóm kiểm thử | {', '.join(payload['suites'])} |",
        f"| Số vòng lặp mỗi mô hình | {repeats} |",
        "| Ngưỡng chấp nhận chính thức | "
        "UNKNOWN (cần team HR & kỹ thuật chốt theo docs/ml/llm-contract.md) |",
        "",
        "## Bảng so sánh tổng hợp",
        "",
        "| Mô hình | Parse F1 | precision@10 | Cohen's kappa | Khớp mức "
        "| Thiên lệch (max / cảnh báo) | P95 (ms) | Chi phí / CV |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for v in variants:
        parse_s = v.get("parse")
        score_s = v.get("score")
        bias_s = v.get("bias")
        tel = v["telemetry"]
        parse_cell = (
            _fmt_num(parse_s["skills_f1"], 3, parse_s["skills_f1_std"], repeats) if parse_s else "—"
        )
        p10_cell = (
            _fmt_pct(score_s["precision_at_10"], score_s["precision_at_10_std"], repeats)
            if score_s
            else "—"
        )
        kappa_cell = (
            _fmt_num(score_s["kappa"], 3, score_s["kappa_std"], repeats) if score_s else "—"
        )
        acc_cell = (
            _fmt_pct(score_s["exact_level_acc"], score_s["exact_level_acc_std"], repeats)
            if score_s
            else "—"
        )
        bias_cell = f"{bias_s['max_delta']} / {bias_s['warnings']}" if bias_s is not None else "—"
        p95_cell = f"{tel['p95_latency_ms']:.1f}" if tel["p95_latency_ms"] is not None else "—"
        cost_cell = _fmt_cost(tel["cost_per_cv_usd"])
        lines.append(
            f"| {v['label']} | {parse_cell} | {p10_cell} | {kappa_cell} | {acc_cell} "
            f"| {bias_cell} | {p95_cell} | {cost_cell} |"
        )
    lines.append("")

    if comparisons:
        lines += [
            "## So sánh theo cặp với mô hình mốc (baseline)",
            "",
            "| Ứng viên | Mốc so sánh | Số mẫu chung "
            "| Thắng / Thua / Hoà | Δ kappa | Δ precision@10 |",
            "|---|---|---|---|---|---|",
        ]
        for cmp_row in comparisons:
            lines.append(
                f"| {cmp_row['candidate']} | {cmp_row['baseline']} | {cmp_row['shared_cases']} "
                f"| {cmp_row['wins']} / {cmp_row['losses']} / {cmp_row['ties']} "
                f"| {cmp_row['delta_kappa']:+.3f} | {cmp_row['delta_precision_at_10']:+.1%} |"
            )
        lines.append("")
        for cmp_row in comparisons:
            if cmp_row["regression_ids"]:
                ids_str = ", ".join(cmp_row["regression_ids"])
                lines.append(
                    f"- Các mã mẫu tụt so với mốc của **{cmp_row['candidate']}** "
                    f"(đã ẩn danh, tối đa 10): `{ids_str}`"
                )
        lines.append("")

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, json_path


def check_baseline_regression(
    current_payload: dict[str, Any],
    baseline_path: Path,
    *,
    max_kappa_drop: float,
) -> tuple[bool, str]:
    """Optional regression gate against a saved JSON comparison report."""
    if max_kappa_drop < 0:
        raise ValueError("max_kappa_drop must be >= 0")
    prior = json.loads(baseline_path.read_text(encoding="utf-8"))
    prior_variants = prior.get("variants") or []
    cur_variants = current_payload.get("variants") or []
    if not prior_variants or not cur_variants:
        return False, "Thiếu dữ liệu variants trong báo cáo mốc hoặc báo cáo hiện tại."
    prior_score = prior_variants[0].get("score") or {}
    cur_score = cur_variants[0].get("score") or {}
    if "kappa" not in prior_score or "kappa" not in cur_score:
        return False, "Không có chỉ số kappa để so sánh hồi quy."
    drop = float(prior_score["kappa"]) - float(cur_score["kappa"])
    if drop > max_kappa_drop:
        return (
            False,
            f"Hồi quy Cohen's kappa vượt ngưỡng: giảm {drop:.4f} > {max_kappa_drop:.4f} "
            f"(mốc {prior_score['kappa']:.4f} → hiện tại {cur_score['kappa']:.4f}).",
        )
    return (
        True,
        f"Đạt cổng hồi quy: Δ kappa = {-drop:+.4f} (ngưỡng giảm tối đa {max_kappa_drop:.4f}).",
    )


def run_comparison(
    specs: Sequence[ModelSpec],
    *,
    data: str = "synthetic",
    suite: SuiteChoice = "all",
    limit: int | None = None,
    repeats: int = 1,
    bias_threshold: int = run_bias_check.BIAS_THRESHOLD,
    client_factory: Callable[[ModelSpec], LLMClient] | None = None,
    reports_dir: Path | None = None,
) -> tuple[dict[str, Any], Path, Path]:
    if not specs:
        raise ValueError("At least one --spec is required")
    if limit is not None and limit < 1:
        raise ValueError("limit must be >= 1")

    synthetic_data: tuple[list[CVLabel], Path, JobDataset] | None = None
    golden_cases: list[GoldenEvalCase] | None = None
    if data == "synthetic":
        sample_dir = ensure_sample_cvs()
        labels, jobs_ds = run_score_eval._load_synthetic(sample_dir)
        if limit is not None:
            labels = labels[:limit]
        synthetic_data = (labels, sample_dir, jobs_ds)
        data_source = f"synthetic ({len(labels)} CV)"
        dataset_slug = "synthetic"
        suites: set[str] = {"parse", "score", "bias"} if suite == "all" else {str(suite)}
    elif data.startswith("golden:"):
        golden_path = Path(data[7:])
        cases = run_score_eval.load_golden_jsonl(golden_path)
        if limit is not None:
            cases = cases[:limit]
        golden_cases = cases
        data_source = f"golden:{golden_path.name} ({len(cases)} mẫu)"
        dataset_slug = f"golden-{golden_path.stem}"
        suites = {"score"}
    else:
        raise ValueError("--data phải là 'synthetic' hoặc 'golden:<tệp.jsonl>'")

    factory = client_factory or (lambda s: build_client_for_spec(s))
    raw_variants = [
        evaluate_variant(
            spec,
            client=factory(spec),
            suites=suites,
            synthetic_data=synthetic_data,
            golden_cases=golden_cases,
            repeats=repeats,
            bias_threshold=bias_threshold,
        )
        for spec in specs
    ]
    comparisons = compute_paired_comparisons(raw_variants)
    public_variants = [
        {k: v for k, v in variant.items() if not k.startswith("_")} for variant in raw_variants
    ]
    payload: dict[str, Any] = {
        "schema_version": 1,
        "generated_at": datetime.now(UTC).isoformat(),
        "data_source": data_source,
        "suites": sorted(suites),
        "repeats": repeats,
        "variants": public_variants,
        "paired_comparisons": comparisons,
    }
    md_path, json_path = _write_reports(
        payload, dataset_slug, reports_dir=reports_dir or REPORTS_DIR
    )
    return payload, md_path, json_path


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--spec",
        action="append",
        required=True,
        help=(
            "Cấu hình mô hình: fake | openai/<model>[@vN] "
            "| anthropic/<model>[@vN] | ollama/<model>[@vN]"
        ),
    )
    parser.add_argument(
        "--pricing",
        action="append",
        default=[],
        help="Đơn giá USD/1M token: provider/model=input_usd,output_usd (lặp lại nhiều lần).",
    )
    parser.add_argument("--data", default="synthetic", help="synthetic | golden:<tệp.jsonl>")
    parser.add_argument("--suite", choices=("all", "score", "parse", "bias"), default="all")
    parser.add_argument("--limit", type=int, default=None, help="Giới hạn số CV/mẫu đầu tiên.")
    parser.add_argument("--repeats", type=int, default=1, help="Số vòng lặp mỗi mô hình (1–5).")
    parser.add_argument("--bias-threshold", type=int, default=run_bias_check.BIAS_THRESHOLD)
    parser.add_argument("--baseline", type=Path, default=None, help="Tệp JSON mốc để kiểm hồi quy.")
    parser.add_argument(
        "--max-kappa-drop",
        type=float,
        default=None,
        help="Ngưỡng giảm kappa tối đa khi bật --baseline.",
    )
    args = parser.parse_args(argv)

    pricing_map = parse_pricing_map(args.pricing)
    specs: list[ModelSpec] = []
    for raw_spec in args.spec:
        base = parse_model_spec(raw_spec)
        rates = pricing_map.get(base.key)
        specs.append(
            ModelSpec(
                provider=base.provider,
                model=base.model,
                prompt_version=base.prompt_version,
                input_cost_per_1m_usd=rates[0] if rates else None,
                output_cost_per_1m_usd=rates[1] if rates else None,
            )
        )

    payload, md_path, json_path = run_comparison(
        specs,
        data=args.data,
        suite=args.suite,
        limit=args.limit,
        repeats=args.repeats,
        bias_threshold=args.bias_threshold,
    )

    print("=== Kết quả so sánh mô hình AI ===")
    for variant in payload["variants"]:
        parts: list[str] = []
        if variant.get("parse"):
            parts.append(f"parse_f1={variant['parse']['skills_f1']:.3f}")
        if variant.get("score"):
            parts.append(f"p@10={variant['score']['precision_at_10']:.1%}")
            parts.append(f"kappa={variant['score']['kappa']:.3f}")
        if variant.get("bias"):
            parts.append(
                f"bias_max={variant['bias']['max_delta']} (warn={variant['bias']['warnings']})"
            )
        tel = variant["telemetry"]
        parts.append(f"p95={tel.get('p95_latency_ms')}ms")
        parts.append(f"cost/cv={_fmt_cost(tel.get('cost_per_cv_usd'))}")
        print(f"  {variant['label']}: {', '.join(parts)}")
    print(f"Báo cáo Markdown: {md_path}")
    print(f"Báo cáo JSON:     {json_path}")

    if args.baseline is not None:
        if args.max_kappa_drop is None:
            sys.exit("Cần truyền --max-kappa-drop khi sử dụng --baseline.")
        ok, message = check_baseline_regression(
            payload, args.baseline, max_kappa_drop=args.max_kappa_drop
        )
        print(message)
        if not ok:
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
