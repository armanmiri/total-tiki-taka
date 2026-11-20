"""Report generation — the shareable leaderboard artifact.

Produces ``results/leaderboard.md`` (committed to the repo, embedded in the
README) and a per-run JSON. Combines deterministic metrics with averaged judge
dimension scores.
"""

from __future__ import annotations

import json
from pathlib import Path
from statistics import mean

from llm_eval.src import metrics as metrics_mod
from llm_eval.src.judge import DIMENSIONS

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"


def summarize_model(records: list[dict], judged: list[dict] | None = None) -> dict:
    """Combine deterministic metrics and optional judge scores for a model.

    Args:
        records: Raw evaluation records.
        judged: Optional judge results corresponding to those records.

    Returns:
        Aggregated metrics keyed by metric name.
    """
    base = metrics_mod.aggregate(records)
    if judged:
        for dim in DIMENSIONS:
            vals = [j[dim] for j in judged if j.get(dim) is not None]
            base[f"judge_{dim}"] = round(mean(vals), 3) if vals else None
    return base


def build_leaderboard(summaries: dict[str, dict], run_date: str = "TBD") -> str:
    """Render a Markdown leaderboard from per-model summaries.

    Args:
        summaries: Metrics keyed by model identifier.
        run_date: Date label shown in the report footer.

    Returns:
        Markdown leaderboard text.
    """
    header = (
        "## Football Domain LLM Leaderboard (PL/UCL QA)\n\n"
        "| Model | Factual Acc | Halluc Rate | Reasoning | Uncertainty | Avg Latency |\n"
        "|-------|-------------|-------------|-----------|-------------|-------------|\n"
    )
    rows = []
    for model, s in summaries.items():
        rows.append(
            f"| {model} "
            f"| {_pct(s.get('factual_accuracy'))} "
            f"| {_pct(s.get('hallucination_rate'))} "
            f"| {_num(s.get('judge_reasoning_quality'))}/3 "
            f"| {_num(s.get('judge_uncertainty_calibration'))}/2 "
            f"| {_num(s.get('avg_latency_s'))}s |"
        )
    footer = (
        f"\n\n_Last run: {run_date} | "
        "200 factual / 50 hallucination / 50 reasoning questions (target set)._\n"
    )
    return header + "\n".join(rows) + footer


def _pct(v) -> str:
    return f"{v * 100:.0f}%" if isinstance(v, (int, float)) else "n/a"


def _num(v) -> str:
    return f"{v:.2f}" if isinstance(v, (int, float)) else "n/a"


def write_reports(summaries: dict[str, dict], run_date: str = "TBD") -> dict:
    """Write Markdown and JSON report artifacts to the results directory.

    Args:
        summaries: Metrics keyed by model identifier.
        run_date: Date label shown in the Markdown report.

    Returns:
        Paths to the Markdown leaderboard and JSON summary.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    md = build_leaderboard(summaries, run_date)
    (RESULTS_DIR / "leaderboard.md").write_text(md)
    (RESULTS_DIR / "summary.json").write_text(json.dumps(summaries, indent=2))
    return {
        "leaderboard": str(RESULTS_DIR / "leaderboard.md"),
        "summary": str(RESULTS_DIR / "summary.json"),
    }
