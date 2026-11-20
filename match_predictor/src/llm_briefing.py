"""LLM reasoning layer — turns a prediction + features into a written briefing.

Uses the shared LLM client (Ollama locally / Bedrock on AWS / mock in dry-run)
and logs the generation to the active Langfuse trace.
"""

from __future__ import annotations

from typing import Any

from match_predictor.src.features import MatchFeatures
from shared.llm import get_llm

SYSTEM = (
    "You are a football analyst. Given match prediction data, write a concise "
    "pre-match briefing (150-200 words). Be specific and cite the stats. Do not "
    "invent numbers that are not provided."
)


def _format_percent(value: float | None) -> str:
    """Format a probability while keeping missing values visibly unavailable.

    Args:
        value: Probability from zero to one, or None when it is unavailable.

    Returns:
        A rounded percentage or the word ``unavailable``.
    """
    return f"{value:.0%}" if value is not None else "unavailable"


def _user_prompt(home: str, away: str, probs: dict[str, float], f: MatchFeatures) -> str:
    """Build the prompt text from prediction and feature values.

    Args:
        home: Home team name.
        away: Away team name.
        probs: Prediction probabilities keyed by outcome.
        f: Features used to produce the prediction.

    Returns:
        The complete analyst prompt with unavailable measurements identified.
    """
    return (
        f"Match: {home} vs {away}\n"
        f"Prediction: Home {_format_percent(probs['home'])} / "
        f"Draw {_format_percent(probs['draw'])} / "
        f"Away {_format_percent(probs['away'])}\n"
        f"{home} form PPG (last 5): {f.home_ppg_5} | season xG diff: {f.home_xg_diff}\n"
        f"{away} form PPG (last 5): {f.away_ppg_5} | season xG diff: {f.away_xg_diff}\n"
        f"Odds-implied: Home {_format_percent(f.implied_home)} / "
        f"Draw {_format_percent(f.implied_draw)} / "
        f"Away {_format_percent(f.implied_away)}\n"
        f"ELO: {home} {f.home_elo:.0f} vs {away} {f.away_elo:.0f} (diff {f.elo_diff:+.0f})\n"
        "Write the briefing now."
    )


def generate_briefing(
    home: str,
    away: str,
    probs: dict[str, float],
    f: MatchFeatures,
    trace: Any | None = None,
) -> str:
    """Generate a concise match briefing from model features and probabilities.

    Args:
        home: Home team name.
        away: Away team name.
        probs: Home, draw, and away probability mapping.
        f: Features used to produce the prediction.
        trace: Optional observability trace.

    Returns:
        The generated pre-match briefing.
    """
    llm = get_llm()
    prompt = _user_prompt(home, away, probs, f)
    result = llm.generate(prompt, system=SYSTEM, temperature=0.4, max_tokens=320, trace=trace)
    return result.text
