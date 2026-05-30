"""Feature engineering — the core ML work.

Implements the feature groups from the roadmap: form, xG, odds-implied
probability, head-to-head, squad strength (ELO), context, season phase. The
public entry point is :func:`build_match_features`, which assembles one feature
row from the shared data sources (mock-backed in dry-run).

Good features beat fancy models — this module is where most of the signal is.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from football_mcp.tools import odds as odds_tool
from football_mcp.tools import standings as standings_tool
from shared import football_data

FEATURE_ORDER = [
    "home_ppg_5", "away_ppg_5",
    "home_xg_for", "home_xg_against", "away_xg_for", "away_xg_against",
    "home_xg_diff", "away_xg_diff",
    "implied_home", "implied_draw", "implied_away",
    "home_elo", "away_elo", "elo_diff",
    "matchday",
]


@dataclass
class MatchFeatures:
    home_ppg_5: float = 0.0
    away_ppg_5: float = 0.0
    home_xg_for: float = 0.0
    home_xg_against: float = 0.0
    away_xg_for: float = 0.0
    away_xg_against: float = 0.0
    home_xg_diff: float = 0.0
    away_xg_diff: float = 0.0
    implied_home: float = 0.33
    implied_draw: float = 0.33
    implied_away: float = 0.33
    home_elo: float = 1500.0
    away_elo: float = 1500.0
    elo_diff: float = 0.0
    matchday: int = 0

    def vector(self) -> list[float]:
        d = asdict(self)
        return [float(d[k]) for k in FEATURE_ORDER]


def _points_from_position(rows: list[dict], team: str) -> float:
    """Crude ELO-ish strength proxy derived from points (until full ELO)."""
    for r in rows:
        if r["team"].lower() == team.lower():
            return 1400.0 + r["points"] * 2.0
    return 1500.0


def build_match_features(home_team: str, away_team: str,
                         matchday: int | None = None,
                         fixture_id: int | None = None) -> MatchFeatures:
    standings = football_data.get_standings("PL")
    f = MatchFeatures(matchday=matchday or 0)

    f.home_ppg_5 = standings_tool.get_form(home_team).get("points_per_game", 0.0)
    f.away_ppg_5 = standings_tool.get_form(away_team).get("points_per_game", 0.0)

    hx = football_data.get_xg_data(home_team)
    ax = football_data.get_xg_data(away_team)
    f.home_xg_for, f.home_xg_against = hx.get("xg_for", 0.0), hx.get("xg_against", 0.0)
    f.away_xg_for, f.away_xg_against = ax.get("xg_for", 0.0), ax.get("xg_against", 0.0)
    f.home_xg_diff = round(f.home_xg_for - f.home_xg_against, 2)
    f.away_xg_diff = round(f.away_xg_for - f.away_xg_against, 2)

    if fixture_id is not None:
        od = odds_tool.get_odds(fixture_id)
        imp = od.get("implied")
        if imp:
            f.implied_home, f.implied_draw, f.implied_away = (
                imp["home"], imp["draw"], imp["away"])

    f.home_elo = _points_from_position(standings, home_team)
    f.away_elo = _points_from_position(standings, away_team)
    f.elo_diff = round(f.home_elo - f.away_elo, 1)
    return f
