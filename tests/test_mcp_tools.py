"""One test per MCP tool — the roadmap's 'one test per tool' integration suite.

All run against mocked data (dry-run), so no API keys or network are needed.
"""

import pytest

from football_mcp.tools import fixtures, odds, players, standings, xg


def test_get_standings_returns_table():
    out = standings.get_standings("PL")
    assert out["league"] == "PL"
    assert len(out["table"]) >= 1
    assert {"position", "team", "points"} <= out["table"][0].keys()


def test_get_form_points_per_game():
    out = standings.get_form("Arsenal", last_n=5)
    assert out["team"] == "Arsenal"
    assert 0 <= out["points_per_game"] <= 3


def test_get_fixtures():
    out = fixtures.get_fixtures("PL")
    assert out["league"] == "PL"
    assert out["fixtures"][0]["home"]


def test_get_results_filters_by_team():
    out = fixtures.get_results("PL", team="Arsenal")
    assert out["results"]  # Arsenal is in the mock fixtures
    for r in out["results"]:
        assert "arsenal" in r["home"].lower() or "arsenal" in r["away"].lower()


def test_get_player_stats_known_player():
    out = players.get_player_stats("Erling Haaland")
    assert out["player"] == "Erling Haaland"
    assert out["goals"] > 0


def test_compare_players_builds_comparison():
    out = players.compare_players("Erling Haaland", "Bukayo Saka")
    assert "goals" in out["comparison"]
    assert set(out["comparison"]["goals"].keys()) == {"Erling Haaland", "Bukayo Saka"}


def test_search_player_fuzzy():
    out = players.search_player("haaland")
    assert out["matches"]
    assert out["matches"][0]["player"] == "Erling Haaland"


def test_get_xg_data():
    out = xg.get_xg_data("Arsenal")
    assert out["team"] == "Arsenal"
    assert out["xg_for"] > 0


def test_get_season_xg_adds_difference():
    out = xg.get_season_xg("Arsenal")
    assert "xg_difference" in out


def test_implied_probabilities_sum_to_one():
    p = odds.implied_probabilities(1.95, 3.80, 3.90)
    assert pytest.approx(sum(p.values()), abs=1e-6) == 1.0


def test_get_odds_includes_implied():
    out = odds.get_odds(1001)
    assert "implied" in out
    assert pytest.approx(sum(out["implied"].values()), abs=1e-6) == 1.0


def test_get_odds_movement_flags_moves():
    out = odds.get_odds_movement(1001, threshold_pct=1.0)
    assert "movement" in out
    assert set(out["movement"].keys()) == {"home", "draw", "away"}
