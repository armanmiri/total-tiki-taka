"""Inference + calibration, with a graceful heuristic fallback.

If a trained model (``models/xgb_v1.pkl``) exists, it is loaded and used.
Otherwise — including the very first run after the initial commit — we fall
back to a transparent ELO+xG heuristic so ``predict_match`` always returns a
sane, calibrated-ish distribution. This keeps the MCP tool and the API working
before any training has happened.
"""

from __future__ import annotations

import math
import pickle
from pathlib import Path

from match_predictor.src.features import MatchFeatures, build_match_features
from shared.observability import trace

MODEL_PATH = Path(__file__).resolve().parents[1] / "models" / "xgb_v1.pkl"


def _softmax(xs: list[float]) -> list[float]:
    m = max(xs)
    exps = [math.exp(x - m) for x in xs]
    s = sum(exps)
    return [e / s for e in exps]


def _heuristic(f: MatchFeatures) -> dict:
    """Build fallback probabilities, omitting unavailable features from strength."""
    home_adv = 0.25
    elo_diff = f.elo_diff if f.elo_diff is not None else 0.0
    home_xg_diff = f.home_xg_diff if f.home_xg_diff is not None else 0.0
    away_xg_diff = f.away_xg_diff if f.away_xg_diff is not None else 0.0
    strength = (elo_diff / 200.0) + (home_xg_diff - away_xg_diff) / 30.0 + home_adv
    home_logit = strength
    away_logit = -strength
    draw_logit = 0.30 - abs(strength) * 0.5  # draws likelier when teams are even
    probs = _softmax([home_logit, draw_logit, away_logit])
    return {"home": round(probs[0], 3), "draw": round(probs[1], 3), "away": round(probs[2], 3)}


def _model_predict(model, f: MatchFeatures) -> dict:
    import numpy as np

    proba = model.predict_proba(np.array([f.vector()]))[0]
    return {
        "home": round(float(proba[0]), 3),
        "draw": round(float(proba[1]), 3),
        "away": round(float(proba[2]), 3),
    }


def predict(
    home_team: str,
    away_team: str,
    matchday: int | None = None,
    fixture_id: int | None = None,
    with_briefing: bool = True,
) -> dict:
    """Predict home, draw, and away probabilities for a football match.

    Args:
        home_team: Home team name.
        away_team: Away team name.
        matchday: Optional matchday number.
        fixture_id: Optional fixture identifier for odds data.
        with_briefing: Whether to generate a natural-language briefing.

    Returns:
        Prediction probabilities, model source, feature values, and optional
        briefing text.
    """
    f = build_match_features(home_team, away_team, matchday, fixture_id)

    with trace(
        "predict_match", tags=["match-predictor"], metadata={"home": home_team, "away": away_team}
    ) as t:
        if MODEL_PATH.exists():
            with open(MODEL_PATH, "rb") as fh:
                model = pickle.load(fh)
            probs = _model_predict(model, f)
            source = "xgboost"
        else:
            probs = _heuristic(f)
            source = "heuristic-fallback"

        result = {
            "home_team": home_team,
            "away_team": away_team,
            "matchday": matchday,
            "prediction": probs,
            "model": source,
            "features": f.__dict__,
        }

        if with_briefing:
            from match_predictor.src.llm_briefing import generate_briefing

            result["briefing"] = generate_briefing(home_team, away_team, probs, f, trace=t)

        t.score(name="confidence", value=max(probs.values()))
    return result
