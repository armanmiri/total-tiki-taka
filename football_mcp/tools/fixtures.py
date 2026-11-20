"""Fixtures / results tools."""

from __future__ import annotations

from shared import football_data


def get_fixtures(league: str = "PL", matchday: int | None = None) -> dict:
    """Return fixture rows with league and matchday metadata.

    Args:
        league: Competition code, such as ``PL``.
        matchday: Optional matchday number.

    Returns:
        A mapping containing the normalized league, matchday, and fixtures.
    """
    rows = football_data.get_fixtures(league, matchday)
    return {"league": league.upper(), "matchday": matchday, "fixtures": rows}


def get_results(league: str = "PL", team: str | None = None, last_n: int = 5) -> dict:
    """Return the most recent results, optionally filtered by team.

    Args:
        league: Competition code, such as ``PL``.
        team: Optional team name to match against either side.
        last_n: Maximum number of rows to return.

    Returns:
        A mapping containing league, team, and result rows.
    """
    rows = football_data.get_fixtures(league)
    if team:
        rows = [r for r in rows if team.lower() in (r["home"].lower(), r["away"].lower())]
    return {"league": league.upper(), "team": team, "results": rows[:last_n]}
