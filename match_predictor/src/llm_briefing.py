"""LLM reasoning layer — turns a prediction + features into a written briefing.

Uses the shared LLM client (Ollama locally / Bedrock on AWS / mock in dry-run)
and logs the generation to the active Langfuse trace.
"""

from __future__ import annotations

from match_predictor.src.features import MatchFeatures
from shared.llm import get_llm

SYSTEM = (
    "You are a football analyst. Given match prediction data, write a concise "
    "pre-match briefing (150-200 words). Be specific and cite the stats. Do not "
    "invent numbers that are not provided."
)


def _user_prompt(home: str, away: str, probs: dict, f: MatchFeatures) -> str:
    return (
        f"Match: {home} vs {away}\n"
        f"Prediction: Home {probs['home']:.0%} / Draw {probs['draw']:.0%} / Away {probs['away']:.0%}\n"
        f"{home} form PPG (last 5): {f.home_ppg_5} | season xG diff: {f.home_xg_diff}\n"
        f"{away} form PPG (last 5): {f.away_ppg_5} | season xG diff: {f.away_xg_diff}\n"
        f"Odds-implied: Home {f.implied_home:.0%} / Draw {f.implied_draw:.0%} / Away {f.implied_away:.0%}\n"
        f"ELO: {home} {f.home_elo:.0f} vs {away} {f.away_elo:.0f} (diff {f.elo_diff:+.0f})\n"
        "Write the briefing now."
    )


def generate_briefing(home: str, away: str, probs: dict, f: MatchFeatures, trace=None) -> str:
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
