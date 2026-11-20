"""Tests for the data-ingestion helpers (pure logic, no network/download)."""

from match_predictor.src import ingest


def test_result_map():
    assert ingest.RESULT_MAP == {"H": 0, "D": 1, "A": 2}


def test_rolling_ppg_uses_prior_results_only():
    hist = {}
    # First game has no prior measurement, then records the points.
    assert ingest._rolling_ppg(hist, "Arsenal", 3) is None
    # Second game: average of prior [3] = 3.0 (this game's points not yet counted).
    assert ingest._rolling_ppg(hist, "Arsenal", 0) == 3.0
    # Third: prior [3, 0] -> 1.5
    assert ingest._rolling_ppg(hist, "Arsenal", 1) == 1.5


def test_elo_update_returns_prematch_and_moves_winner_up():
    elo = {"A": 1500.0, "B": 1500.0}
    pre_home, pre_away = ingest._elo_update(elo, "A", "B", 0)  # home win
    assert (pre_home, pre_away) == (1500.0, 1500.0)  # pre-match (no leakage)
    assert elo["A"] > 1500.0 and elo["B"] < 1500.0  # winner gains, loser loses


def test_default_seasons_are_five():
    assert len(ingest.DEFAULT_SEASONS) == 5
