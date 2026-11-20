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
from typing import Any, Callable

import httpx

from shared import cache
from shared.config import settings

log = logging.getLogger("football_ai.football_data")

FOOTBALL_DATA_BASE = "https://api.football-data.org/v4"
LEAGUE_CODES = {"PL": "PL", "UCL": "CL"}  # football-data.org competition codes
_MISSING_KEY_WARNING_EMITTED = False

# --------------------------------------------------------------------------- #
# Mock data — small but realistic, enough to drive every tool in dry-run.
# --------------------------------------------------------------------------- #
_MOCK_STANDINGS = {
    "PL": [
        {"position": 1, "team": "Arsenal", "played": 30, "points": 71, "gd": 42, "form": "WWDWW"},
        {
            "position": 2,
            "team": "Manchester City",
            "played": 30,
            "points": 69,
            "gd": 45,
            "form": "WWWDL",
        },
        {"position": 3, "team": "Liverpool", "played": 30, "points": 67, "gd": 38, "form": "WDWWL"},
        {"position": 4, "team": "Chelsea", "played": 30, "points": 60, "gd": 22, "form": "WLWWD"},
    ],
}

_MOCK_FIXTURES = {
    "PL": [
        {
            "fixture_id": 1001,
            "home": "Arsenal",
            "away": "Chelsea",
            "utc_date": "2025-04-12T16:30:00Z",
            "venue": "Emirates Stadium",
            "matchday": 31,
        },
        {
            "fixture_id": 1002,
            "home": "Liverpool",
            "away": "Manchester City",
            "utc_date": "2025-04-13T15:00:00Z",
            "venue": "Anfield",
            "matchday": 31,
        },
    ],
}

_MOCK_PLAYERS = {
    "erling haaland": {
        "player": "Erling Haaland",
        "team": "Manchester City",
        "goals": 22,
        "assists": 5,
        "xg": 20.4,
        "xa": 4.1,
        "minutes": 2480,
        "rating": 7.6,
    },
    "bukayo saka": {
        "player": "Bukayo Saka",
        "team": "Arsenal",
        "goals": 13,
        "assists": 11,
        "xg": 11.2,
        "xa": 9.8,
        "minutes": 2610,
        "rating": 7.8,
    },
}

_MOCK_XG = {
    "arsenal": {
        "team": "Arsenal",
        "xg_for": 58.3,
        "xg_against": 28.1,
        "goals_for": 64,
        "goals_against": 22,
        "performance": "+5.7 vs xG",
    },
    "chelsea": {
        "team": "Chelsea",
        "xg_for": 49.0,
        "xg_against": 35.5,
        "goals_for": 47,
        "goals_against": 25,
        "performance": "-2.0 vs xG",
    },
}

_MOCK_ODDS = {
    1001: {
        "fixture_id": 1001,
        "home": "Arsenal",
        "away": "Chelsea",
        "bookmakers": [{"name": "Pinnacle", "home": 1.95, "draw": 3.80, "away": 3.90}],
        "opening": {"home": 2.05, "draw": 3.70, "away": 3.75},
    },
}


def _use_mock() -> bool:
    """Select mock data only for dry-run or an explicitly unavailable API key."""
    global _MISSING_KEY_WARNING_EMITTED
    if settings.dry_run:
        return True
    if not settings.football_data_api_key:
        if not _MISSING_KEY_WARNING_EMITTED:
            log.warning(
                "FOOTBALL_DATA_API_KEY is missing; football-data requests use marked mock data."
            )
            _MISSING_KEY_WARNING_EMITTED = True
        return True
    return False


def _mock_rows(rows: list[dict]) -> list[dict]:
    """Copy mock rows and mark their source for downstream callers."""
    return [{**row, "source": "mock"} for row in rows]


def _mock_record(
    record: dict | None,
    *,
    field: str,
    name: str,
    reason: str,
) -> dict:
    """Copy a mock record or describe unavailable data without inventing values."""
    if record is None:
        return {field: name, "note": reason, "source": "mock"}
    return {**record, "source": "mock"}


def _optional_stat(value: Any, convert: Callable[[Any], int | float]) -> int | float | None:
    """Convert an available external statistic while preserving missing values."""
    import pandas as pd

    if value is None or pd.isna(value):
        return None
    try:
        return convert(value)
    except (TypeError, ValueError):
        return None


def _fd_get(path: str) -> dict:
    headers = {"X-Auth-Token": settings.football_data_api_key or ""}
    resp = httpx.get(f"{FOOTBALL_DATA_BASE}{path}", headers=headers, timeout=30)
    resp.raise_for_status()
    return resp.json()


# --------------------------------------------------------------------------- #
# Public fetch functions — used by football_mcp tools and match_predictor.
# --------------------------------------------------------------------------- #
def get_standings(league: str = "PL", season: int | None = None) -> list[dict]:
    """Fetch league standings from the configured provider or local fixtures.

    Args:
        league: Competition code, such as ``PL``.
        season: Optional season start year.

    Returns:
        Standing rows for the requested competition.
    """
    league = league.upper()
    if _use_mock():
        return _mock_rows(_MOCK_STANDINGS.get(league, []))

    def _producer():
        code = LEAGUE_CODES.get(league, "PL")
        data = _fd_get(f"/competitions/{code}/standings")
        table = data["standings"][0]["table"]
        return [
            {
                "position": r["position"],
                "team": r["team"]["name"],
                "played": r["playedGames"],
                "points": r["points"],
                "gd": r["goalDifference"],
                "form": r.get("form", ""),
            }
            for r in table
        ]

    return cache.cached(f"standings:{league}:{season}", cache.TTL_STANDINGS, _producer)


def get_fixtures(league: str = "PL", matchday: int | None = None) -> list[dict]:
    """Fetch fixtures for a league and optional matchday.

    Args:
        league: Competition code, such as ``PL``.
        matchday: Optional matchday number.

    Returns:
        Fixture rows returned by the selected data source.
    """
    league = league.upper()
    if _use_mock():
        return _mock_rows(_MOCK_FIXTURES.get(league, []))

    def _producer():
        code = LEAGUE_CODES.get(league, "PL")
        q = f"?matchday={matchday}" if matchday else ""
        data = _fd_get(f"/competitions/{code}/matches{q}")
        out = []
        for m in data.get("matches", []):
            out.append(
                {
                    "fixture_id": m["id"],
                    "home": m["homeTeam"]["name"],
                    "away": m["awayTeam"]["name"],
                    "utc_date": m["utcDate"],
                    "venue": m.get("venue", ""),
                    "matchday": m.get("matchday"),
                }
            )
        return out

    return cache.cached(f"fixtures:{league}:{matchday}", cache.TTL_FIXTURES, _producer)


def get_player_stats(player_name: str, season: int | None = None) -> dict:
    """Fetch player statistics from FBref or explicitly marked mock data.

    Args:
        player_name: Player to look up.
        season: Optional season start year.

    Returns:
        Available statistics, an explicitly marked mock record, or a note that
        explains why real data could not be loaded.
    """
    if settings.dry_run:
        return _mock_record(
            _MOCK_PLAYERS.get(player_name.lower().strip()),
            field="player",
            name=player_name,
            reason="player data is unavailable in mock mode",
        )

    def _producer():
        try:
            import soccerdata as sd

            fbref = sd.FBref(
                leagues="ENG-Premier League", seasons=[str(season)] if season else ["2324"]
            )
            stats = fbref.read_player_season_stats(stat_type="standard")
            mask = stats.index.get_level_values("player").str.lower() == player_name.lower().strip()
            rows = stats[mask]
            if len(rows) == 0:
                return {"player": player_name, "note": "no FBref match", "source": "fbref"}
            r = rows.iloc[0]
            return {
                "player": player_name,
                "team": rows.index.get_level_values("team")[0],
                "goals": _optional_stat(r.get(("Performance", "Gls")), int),
                "assists": _optional_stat(r.get(("Performance", "Ast")), int),
                "xg": _optional_stat(r.get(("Expected", "xG")), float),
                "xa": _optional_stat(r.get(("Expected", "xAG")), float),
                "source": "fbref",
            }
        except ImportError:
            log.warning("soccerdata is unavailable; FBref stats cannot be loaded.")
            return {"player": player_name, "note": "install .[data] for FBref"}
        except Exception as exc:  # network/schema drift
            log.warning("FBref lookup failed; player statistics are unavailable: %s", exc)
            return {"player": player_name, "note": "FBref lookup failed"}

    return cache.cached(f"player:{player_name.lower()}:{season}", cache.TTL_HISTORICAL, _producer)


def get_xg_data(team: str, season: int | None = None) -> dict:
    """Fetch expected-goals statistics or explicitly marked mock data.

    Args:
        team: Team name to look up.
        season: Optional season start year.

    Returns:
        Available xG statistics, an explicitly marked mock record, or a note
        that explains why real data could not be loaded.
    """
    if settings.dry_run:
        return _mock_record(
            _MOCK_XG.get(team.lower().strip()),
            field="team",
            name=team,
            reason="expected-goals data is unavailable in mock mode",
        )

    def _producer():
        try:
            import soccerdata as sd

            us = sd.Understat(
                leagues="ENG-Premier League", seasons=[str(season)] if season else ["2324"]
            )
            team_stats = us.read_team_match_stats()
            mask = team_stats.index.get_level_values("team").str.lower() == team.lower().strip()
            rows = team_stats[mask]
            if len(rows) == 0:
                return {"team": team, "note": "no Understat match", "source": "understat"}
            xg_for = float(rows["xg"].sum())
            xg_against = float(rows["xga"].sum())
            return {
                "team": team,
                "xg_for": round(xg_for, 1),
                "xg_against": round(xg_against, 1),
                "performance": (
                    f"{rows['xg'].sum() - rows.get('scored', rows['xg']).sum():+.1f} vs xG"
                ),
                "source": "understat",
            }
        except ImportError:
            log.warning("soccerdata is unavailable; Understat xG cannot be loaded.")
            return {"team": team, "note": "install .[data] for Understat"}
        except Exception as exc:
            log.warning("Understat lookup failed; xG values are unavailable: %s", exc)
            return {"team": team, "note": "Understat lookup failed"}

    return cache.cached(f"xg:{team.lower()}:{season}", cache.TTL_HISTORICAL, _producer)


def get_odds(fixture_id: int) -> dict:
    """Fetch odds for a fixture identifier.

    Args:
        fixture_id: Positive provider fixture identifier.

    Returns:
        Odds data returned by the selected data source.
    """
    if settings.dry_run:
        record = _MOCK_ODDS.get(fixture_id)
        if record is None:
            return {"fixture_id": fixture_id, "note": "no mock odds available", "source": "mock"}
        return {**record, "source": "mock"}
    if not settings.odds_api_key:
        log.warning("ODDS_API_KEY is missing; odds values are unavailable.")
        return {"fixture_id": fixture_id, "note": "configure ODDS_API_KEY to load odds"}
    log.warning("Odds API integration is not configured; odds values are unavailable.")
    return {"fixture_id": fixture_id, "note": "odds provider integration is unavailable"}
