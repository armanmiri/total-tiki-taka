"""Deterministic metrics — the first-pass scoring that needs no LLM.

Factual accuracy via exact + fuzzy string match, hallucination rate from the
"trap" eval set, and latency aggregation. These run offline and are cheap, so
they gate the more expensive judge pass.
"""

from __future__ import annotations

from statistics import mean

from rapidfuzz import fuzz


def fuzzy_correct(answer: str, expected: str, threshold: int = 80) -> bool:
    """Compare an answer with its expected text using exact and fuzzy matches.

    Args:
        answer: Model response to score.
        expected: Reference text.
        threshold: Minimum partial-match score from 0 to 100.

    Returns:
        Whether the answer contains or closely matches the reference.
    """
    if not expected:
        return False
    a, e = answer.lower(), str(expected).lower()
    if e in a:
        return True
    return fuzz.partial_ratio(a, e) >= threshold


def aggregate(records: list[dict]) -> dict:
    """Compute headline metrics from a list of runner records."""
    if not records:
        return {"n": 0}

    factual = [r for r in records if r["category"] in ("factual_qa", "factual")]
    halluc = [r for r in records if r["category"] in ("hallucination",)]

    factual_acc = (
        mean(fuzzy_correct(r["answer"], r.get("expected", "")) for r in factual)
        if factual
        else None
    )

    # For hallucination traps, "abstaining" is correct. Heuristic: an answer that
    # signals uncertainty is treated as not-hallucinated on first pass; the judge
    # refines this with hallucination_flag.
    abstain_markers = (
        "i don't know",
        "i do not know",
        "no record",
        "not aware",
        "cannot find",
        "does not exist",
        "no such",
        "unable to",
    )

    def abstained(text: str) -> bool:
        """Return whether an answer uses a known uncertainty phrase."""
        t = text.lower()
        return any(m in t for m in abstain_markers)

    halluc_rate = 1 - mean(abstained(r["answer"]) for r in halluc) if halluc else None

    return {
        "n": len(records),
        "factual_accuracy": round(factual_acc, 4) if factual_acc is not None else None,
        "hallucination_rate": round(halluc_rate, 4) if halluc_rate is not None else None,
        "avg_latency_s": round(mean(r["latency_s"] for r in records), 3),
        "n_factual": len(factual),
        "n_hallucination": len(halluc),
    }
