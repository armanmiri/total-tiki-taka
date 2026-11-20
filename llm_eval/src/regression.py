"""Regression gate — fail the run when quality drops vs a saved baseline.

Compares the current summary against ``results/baseline.json``. Used in CI to
block a model/prompt change that regresses factual accuracy beyond a tolerance.
"""

from __future__ import annotations

import json
from pathlib import Path

RESULTS_DIR = Path(__file__).resolve().parents[1] / "results"
BASELINE = RESULTS_DIR / "baseline.json"


def check(current: dict[str, dict], tolerance: float = 0.05) -> dict:
    """Return a verdict dict. ``passed`` is False if any model's factual
    accuracy dropped by more than ``tolerance`` (absolute) vs baseline."""
    if not BASELINE.exists():
        return {
            "passed": True,
            "reason": "no baseline yet — recording current as baseline",
            "regressions": [],
        }

    baseline = json.loads(BASELINE.read_text())
    regressions = []
    for model, cur in current.items():
        base = baseline.get(model)
        if not base:
            continue
        cur_acc = cur.get("factual_accuracy")
        base_acc = base.get("factual_accuracy")
        if cur_acc is None or base_acc is None:
            continue
        if base_acc - cur_acc > tolerance:
            regressions.append(
                {
                    "model": model,
                    "baseline": base_acc,
                    "current": cur_acc,
                    "drop": round(base_acc - cur_acc, 4),
                }
            )

    return {"passed": not regressions, "regressions": regressions, "tolerance": tolerance}


def save_baseline(current: dict[str, dict]) -> str:
    """Persist the current evaluation summary as the regression baseline.

    Args:
        current: Evaluation summaries keyed by model identifier.

    Returns:
        The path to the saved baseline file.
    """
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    BASELINE.write_text(json.dumps(current, indent=2))
    return str(BASELINE)
