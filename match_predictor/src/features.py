"""Feature engineering — the core ML work.

Implements the feature groups from the roadmap: form, xG, odds-implied
probability, head-to-head, squad strength (ELO), context, season phase. The
public entry point is :func:`build_match_features`, which assembles one feature
row from the shared data sources (mock-backed in dry-run).

Good features beat fancy models — this module is where most of the signal is.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from math import nan

from football_mcp.tools import odds as odds_tool
from football_mcp.tools import standings as standings_tool
from shared import football_data

FEATURE_ORDER = [
    "home_ppg_5",
    "away_ppg_5",
    "home_xg_for",
    "home_xg_against",
    "away_xg_for",
    "away_xg_against",
    "home_xg_diff",
    "away_xg_diff",
    "implied_home",
    "implied_draw",
    "implied_away",
    "home_elo",
    "away_elo",
    "elo_diff",
    "matchday",
]


@dataclass
class MatchFeatures:
    """Hold the ordered numeric inputs used by the prediction model.

    Attributes:
        home_ppg_5: Home team's recent points per match, when available.
        away_ppg_5: Away team's recent points per match, when available.
        home_xg_for: Home team's expected goals for the selected season.
        home_xg_against: Home team's expected goals conceded.
        away_xg_for: Away team's expected goals for the selected season.
        away_xg_against: Away team's expected goals conceded.
        home_xg_diff: Home team's expected-goals difference, when available.
        away_xg_diff: Away team's expected-goals difference, when available.
        implied_home: Odds-implied home probability, when available.
        implied_draw: Odds-implied draw probability, when available.
        implied_away: Odds-implied away probability, when available.
        home_elo: Home team's strength proxy, when standings are available.
        away_elo: Away team's strength proxy, when standings are available.
        elo_diff: Home-minus-away strength, when available.
        matchday: Matchday number when known.
    """

    home_ppg_5: float | None = None
    away_ppg_5: float | None = None
    home_xg_for: float | None = None
    home_xg_against: float | None = None
    away_xg_for: float | None = None
    away_xg_against: float | None = None
    home_xg_diff: float | None = None
    away_xg_diff: float | None = None
    implied_home: float | None = None
    implied_draw: float | None = None
    implied_away: float | None = None
    home_elo: float | None = None
    away_elo: float | None = None
    elo_diff: float | None = None
    matchday: int = 0

    def vector(self) -> list[float]:
        """Return feature values in the model's declared input order.

        Returns:
            Numeric feature vector matching ``FEATURE_ORDER``.
        """
        d = asdict(self)
        return [float(d[k]) if d[k] is not None else nan for k in FEATURE_ORDER]


def _points_from_position(rows: list[dict], team: str) -> float | None:
    """Crude ELO-ish strength proxy derived from points (until full ELO)."""
    for r in rows:
        if r["team"].lower() == team.lower():
            return 1400.0 + r["points"] * 2.0
    return None


def build_match_features(
    home_team: str, away_team: str, matchday: int | None = None, fixture_id: int | None = None
) -> MatchFeatures:
    """Assemble model features from standings, form, xG, and optional odds.

    Args:
        home_team: Home team name.
        away_team: Away team name.
        matchday: Optional matchday number.
        fixture_id: Optional fixture identifier for odds lookup.

    Returns:
        Feature record used by the predictor.
    """
    standings = football_data.get_standings("PL")
    f = MatchFeatures(matchday=matchday or 0)

    f.home_ppg_5 = standings_tool.get_form(home_team).get("points_per_game")
    f.away_ppg_5 = standings_tool.get_form(away_team).get("points_per_game")

    hx = football_data.get_xg_data(home_team)
    ax = football_data.get_xg_data(away_team)
    f.home_xg_for, f.home_xg_against = hx.get("xg_for"), hx.get("xg_against")
    f.away_xg_for, f.away_xg_against = ax.get("xg_for"), ax.get("xg_against")
    if f.home_xg_for is not None and f.home_xg_against is not None:
        f.home_xg_diff = round(f.home_xg_for - f.home_xg_against, 2)
    if f.away_xg_for is not None and f.away_xg_against is not None:
        f.away_xg_diff = round(f.away_xg_for - f.away_xg_against, 2)

    if fixture_id is not None:
        od = odds_tool.get_odds(fixture_id)
        imp = od.get("implied")
        if imp:
            f.implied_home, f.implied_draw, f.implied_away = (imp["home"], imp["draw"], imp["away"])

    f.home_elo = _points_from_position(standings, home_team)
    f.away_elo = _points_from_position(standings, away_team)
    if f.home_elo is not None and f.away_elo is not None:
        f.elo_diff = round(f.home_elo - f.away_elo, 1)
    return f
