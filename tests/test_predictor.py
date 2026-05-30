"""Tests for the match predictor: features, heuristic prediction, briefing."""

import pytest

from match_predictor.src.features import FEATURE_ORDER, build_match_features
from match_predictor.src.predict import _heuristic, _softmax, predict


def test_softmax_sums_to_one():
    p = _softmax([1.0, 0.5, -0.5])
    assert pytest.approx(sum(p), abs=1e-9) == 1.0
    assert all(x > 0 for x in p)


def test_build_features_vector_length_matches_order():
    f = build_match_features("Arsenal", "Chelsea", matchday=31)
    assert len(f.vector()) == len(FEATURE_ORDER)


def test_heuristic_probabilities_valid():
    f = build_match_features("Arsenal", "Chelsea", matchday=31)
    p = _heuristic(f)
    assert pytest.approx(p["home"] + p["draw"] + p["away"], abs=1e-3) == 1.0
    assert all(0 <= v <= 1 for v in p.values())


def test_stronger_home_team_favoured():
    # Arsenal sit above Chelsea in the mock table -> higher home prob than away.
    f = build_match_features("Arsenal", "Chelsea")
    p = _heuristic(f)
    assert p["home"] > p["away"]


def test_predict_end_to_end_dry_run():
    out = predict("Arsenal", "Chelsea", matchday=31, with_briefing=True)
    assert out["model"] in ("heuristic-fallback", "xgboost")
    assert set(out["prediction"].keys()) == {"home", "draw", "away"}
    assert out["briefing"].startswith("[mock")  # mock LLM in dry-run


def test_predict_without_briefing():
    out = predict("Liverpool", "Manchester City", with_briefing=False)
    assert "briefing" not in out
