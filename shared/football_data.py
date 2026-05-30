"""Thin football data-source client with built-in mock fallback.

Real mode hits football-data.org / The Odds API (free tiers) through the TTL
cache. ``--dry-run`` / missing keys returns deterministic fixtures so the MCP
server, the predictor, and the eval harness all work end-to-end offline.

This is intentionally small: the MCP tools own the *schema*, this owns the
*fetch*. Scrapers (FBref / Understat) are stubbed here with mock data and are
the first thing to flesh out in Week 2 of the roadmap.
"""

from __future__ import annotations

import logging

import httpx

from shared import cache
from shared.config import settings

log = logging.getLogger("football_ai.football_data")

FOOTBALL_DATA_BASE = "https://api.football-data.org/v4"
LEAGUE_CODES = {"PL": "PL", "UCL": "CL"}  # football-data.org competition codes

# --------------------------------------------------------------------------- #
# Mock data — small but realistic, enough to drive every tool in dry-run.
# --------------------------------------------------------------------------- #
_MOCK_STANDINGS = {
    "PL": [
        {"position": 1, "team": "Arsenal", "played": 30, "points": 71, "gd": 42, "form": "WWDWW"},
        {"position": 2, "team": "Manchester City", "played": 30, "points": 69, "gd": 45, "form": "WWWDL"},
        {"position": 3, "team": "Liverpool", "played": 30, "points": 67, "gd": 38, "form": "WDWWL"},
        {"position": 4, "team": "Chelsea", "played": 30, "points": 60, "gd": 22, "form": "WLWWD"},
    ],
}

_MOCK_FIXTURES = {
    "PL": [
        {"fixture_id": 1001, "home": "Arsenal", "away": "Chelsea",
         "utc_date": "2025-04-12T16:30:00Z", "venue": "Emirates Stadium", "matchday": 31},
        {"fixture_id": 1002, "home": "Liverpool", "away": "Manchester City",
         "utc_date": "2025-04-13T15:00:00Z", "venue": "Anfield", "matchday": 31},
    ],
}

_MOCK_PLAYERS = {
    "erling haaland": {"player": "Erling Haaland", "team": "Manchester City",
                       "goals": 22, "assists": 5, "xg": 20.4, "xa": 4.1, "minutes": 2480, "rating": 7.6},
    "bukayo saka": {"player": "Bukayo Saka", "team": "Arsenal",
                    "goals": 13, "assists": 11, "xg": 11.2, "xa": 9.8, "minutes": 2610, "rating": 7.8},
}

_MOCK_XG = {
    "arsenal": {"team": "Arsenal", "xg_for": 58.3, "xg_against": 28.1,
                "goals_for": 64, "goals_against": 22, "performance": "+5.7 vs xG"},
    "chelsea": {"team": "Chelsea", "xg_for": 49.0, "xg_against": 35.5,
                "goals_for": 47, "goals_against": 25, "performance": "-2.0 vs xG"},
}

_MOCK_ODDS = {
    1001: {"fixture_id": 1001, "home": "Arsenal", "away": "Chelsea",
           "bookmakers": [{"name": "Pinnacle", "home": 1.95, "draw": 3.80, "away": 3.90}],
           "opening": {"home": 2.05, "draw": 3.70, "away": 3.75}},
}


def _use_mock() -> bool:
    return settings.dry_run or not settings.football_data_api_key


def _fd_get(path: str) -> dict:
    headers = {"X-Auth-Token": settings.football_data_api_key or ""}
    resp = httpx.get(f"{FOOTBALL_DATA_BASE}{path}", headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


# --------------------------------------------------------------------------- #
# Public fetch functions — used by football_mcp tools and match_predictor.
# --------------------------------------------------------------------------- #
def get_standings(league: str = "PL", season: int | None = None) -> list[dict]:
    league = league.upper()
    if _use_mock():
        return _MOCK_STANDINGS.get(league, _MOCK_STANDINGS["PL"])

    def _producer():
        code = LEAGUE_CODES.get(league, "PL")
        data = _fd_get(f"/competitions/{code}/standings")
        table = data["standings"][0]["table"]
        return [
            {"position": r["position"], "team": r["team"]["name"], "played": r["playedGames"],
             "points": r["points"], "gd": r["goalDifference"], "form": r.get("form", "")}
            for r in table
        ]

    return cache.cached(f"standings:{league}:{season}", cache.TTL_STANDINGS, _producer)


def get_fixtures(league: str = "PL", matchday: int | None = None) -> list[dict]:
    league = league.upper()
    if _use_mock():
        return _MOCK_FIXTURES.get(league, _MOCK_FIXTURES["PL"])

    def _producer():
        code = LEAGUE_CODES.get(league, "PL")
        q = f"?matchday={matchday}" if matchday else ""
        data = _fd_get(f"/competitions/{code}/matches{q}")
        out = []
        for m in data.get("matches", []):
            out.append({
                "fixture_id": m["id"], "home": m["homeTeam"]["name"], "away": m["awayTeam"]["name"],
                "utc_date": m["utcDate"], "venue": m.get("venue", ""), "matchday": m.get("matchday"),
            })
        return out

    return cache.cached(f"fixtures:{league}:{matchday}", cache.TTL_FIXTURES, _producer)


def get_player_stats(player_name: str, season: int | None = None) -> dict:
    """Player stats via FBref (soccerdata) when available, else mock.

    Real data needs the optional `soccerdata` package (pip install ".[data]").
    Falls back to mock in dry-run, when soccerdata is missing, or on any error,
    so this is always safe to call.
    """
    if settings.dry_run:
        return _MOCK_PLAYERS.get(player_name.lower().strip(),
                                 {"player": player_name, "note": "mock (dry-run)"})

    def _producer():
        try:
            import soccerdata as sd

            fbref = sd.FBref(leagues="ENG-Premier League",
                             seasons=[str(season)] if season else ["2324"])
            stats = fbref.read_player_season_stats(stat_type="standard")
            mask = stats.index.get_level_values("player").str.lower() == player_name.lower().strip()
            rows = stats[mask]
            if len(rows) == 0:
                return _MOCK_PLAYERS.get(player_name.lower().strip(),
                                         {"player": player_name, "note": "no FBref match"})
            r = rows.iloc[0]
            return {"player": player_name, "team": rows.index.get_level_values("team")[0],
                    "goals": int(r.get(("Performance", "Gls"), 0)),
                    "assists": int(r.get(("Performance", "Ast"), 0)),
                    "xg": float(r.get(("Expected", "xG"), 0.0)),
                    "xa": float(r.get(("Expected", "xAG"), 0.0)),
                    "source": "fbref"}
        except ImportError:
            return _MOCK_PLAYERS.get(player_name.lower().strip(),
                                     {"player": player_name, "note": "install .[data] for FBref"})
        except Exception as exc:  # network/schema drift
            log.warning("FBref lookup failed (%s); using mock.", exc)
            return _MOCK_PLAYERS.get(player_name.lower().strip(),
                                     {"player": player_name, "note": "fbref error"})

    return cache.cached(f"player:{player_name.lower()}:{season}", cache.TTL_HISTORICAL, _producer)


def get_xg_data(team: str, season: int | None = None) -> dict:
    """Team xG via Understat (soccerdata) when available, else mock."""
    if settings.dry_run:
        return _MOCK_XG.get(team.lower().strip(), {"team": team, "note": "mock (dry-run)"})

    def _producer():
        try:
            import soccerdata as sd

            us = sd.Understat(leagues="ENG-Premier League",
                              seasons=[str(season)] if season else ["2324"])
            team_stats = us.read_team_match_stats()
            mask = team_stats.index.get_level_values("team").str.lower() == team.lower().strip()
            rows = team_stats[mask]
            if len(rows) == 0:
                return _MOCK_XG.get(team.lower().strip(), {"team": team, "note": "no Understat match"})
            xg_for = float(rows["xg"].sum())
            xg_against = float(rows["xga"].sum())
            return {"team": team, "xg_for": round(xg_for, 1), "xg_against": round(xg_against, 1),
                    "performance": f"{rows['xg'].sum() - rows.get('scored', rows['xg']).sum():+.1f} vs xG",
                    "source": "understat"}
        except ImportError:
            return _MOCK_XG.get(team.lower().strip(), {"team": team, "note": "install .[data] for Understat"})
        except Exception as exc:
            log.warning("Understat lookup failed (%s); using mock.", exc)
            return _MOCK_XG.get(team.lower().strip(), {"team": team, "note": "understat error"})

    return cache.cached(f"xg:{team.lower()}:{season}", cache.TTL_HISTORICAL, _producer)


def get_odds(fixture_id: int) -> dict:
    if _use_mock() or not settings.odds_api_key:
        return _MOCK_ODDS.get(fixture_id, {"fixture_id": fixture_id, "note": "no odds available"})
    # Real Odds API integration is Week 3 of the roadmap.
    return _MOCK_ODDS.get(fixture_id, {"fixture_id": fixture_id, "note": "no odds available"})
