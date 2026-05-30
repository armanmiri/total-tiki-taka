"""Fixtures / results tools."""

from __future__ import annotations

from shared import football_data


def get_fixtures(league: str = "PL", matchday: int | None = None) -> dict:
    rows = football_data.get_fixtures(league, matchday)
    return {"league": league.upper(), "matchday": matchday, "fixtures": rows}


def get_results(league: str = "PL", team: str | None = None, last_n: int = 5) -> dict:
    rows = football_data.get_fixtures(league)
    if team:
        rows = [r for r in rows if team.lower() in (r["home"].lower(), r["away"].lower())]
    return {"league": league.upper(), "team": team, "results": rows[:last_n]}
