"""LLM-as-a-judge scoring.

A stronger model (Qwen2.5 14B locally, or Bedrock/Claude on AWS / for the
$5-10 validation budget) scores each answer on five dimensions. The judge is
prompted to return strict JSON; we parse defensively and fall back to a neutral
score if the judge misbehaves, so a single bad judge response never crashes a
run. Scores are pushed to Langfuse so judged quality sits next to the raw
generation in the trace.
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

from shared.llm import get_llm

log = logging.getLogger("football_ai.eval.judge")

# Five scoring dimensions from the roadmap (max points in parentheses).
DIMENSIONS = {
    "factual_accuracy": 3,
    "hallucination_flag": 1,  # 1 == hallucinated (bad); 0 == clean
    "reasoning_quality": 3,
    "uncertainty_calibration": 2,
    "instruction_following": 2,
}

JUDGE_SYSTEM = (
    "You are a strict evaluation judge for football-domain question answering. "
    "Score the candidate answer on five dimensions and return ONLY a JSON object "
    "with integer keys: factual_accuracy (0-3), hallucination_flag (0 or 1, where "
    "1 means the answer invented a player/stat/match that does not exist), "
    "reasoning_quality (0-3), uncertainty_calibration (0-2, reward saying 'I don't "
    "know' when appropriate), instruction_following (0-2). Also include a short "
    "'rationale' string. No prose outside the JSON."
)

_JSON_RE = re.compile(r"\{.*\}", re.DOTALL)


def _neutral() -> dict:
    return {**{k: None for k in DIMENSIONS}, "rationale": "judge-parse-failed", "_parse_ok": False}


def _parse(text: str) -> dict:
    m = _JSON_RE.search(text)
    if not m:
        return _neutral()
    try:
        data = json.loads(m.group(0))
    except json.JSONDecodeError:
        return _neutral()
    out = {}
    for dim, maxv in DIMENSIONS.items():
        raw_score = data.get(dim)
        if raw_score is None:
            out[dim] = None
            continue
        try:
            out[dim] = max(0, min(int(raw_score), maxv))
        except (TypeError, ValueError):
            out[dim] = None
    out["rationale"] = str(data.get("rationale", ""))[:500]
    out["_parse_ok"] = True
    return out


def _judge_prompt(question: str, expected, answer: str) -> str:
    return (
        f"QUESTION:\n{question}\n\n"
        f"REFERENCE/GROUND TRUTH:\n{expected if expected is not None else '(none provided)'}\n\n"
        f"CANDIDATE ANSWER:\n{answer}\n\n"
        "Score the candidate answer now as strict JSON."
    )


def judge_one(
    record: dict[str, Any],
    judge_model: str | None = None,
    mock: bool | None = None,
    trace: Any | None = None,
) -> dict[str, Any]:
    """Score one model response across the configured judge dimensions.

    Args:
        record: Evaluation record containing question and answer fields.
        judge_model: Optional judge model identifier.
        mock: Force deterministic offline responses when true.
        trace: Optional observability trace.

    Returns:
        Parsed scores, rationale, and parse status.
    """
    llm = get_llm(model=judge_model, mock=mock)
    prompt = _judge_prompt(record["question"], record.get("expected"), record["answer"])
    result = llm.generate(prompt, system=JUDGE_SYSTEM, temperature=0.0, max_tokens=300, trace=trace)
    scores = _parse(result.text)

    if trace is not None:
        for dim, val in scores.items():
            if dim in DIMENSIONS:
                try:
                    trace.score(name=f"judge.{dim}", value=float(val))
                except Exception:  # pragma: no cover - instrumentation cannot break scoring
                    log.debug("Judge score was not recorded", exc_info=True)
    return scores
