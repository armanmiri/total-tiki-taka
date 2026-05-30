"""Standings / league table tools."""

from __future__ import annotations

from shared import football_data


def get_standings(league: str = "PL", season: int | None = None) -> dict:
    rows = football_data.get_standings(league, season)
    return {"league": league.upper(), "season": season, "table": rows}


def get_form(team: str, last_n: int = 5) -> dict:
    """Derive a team's recent form from the standings ``form`` string."""
    rows = football_data.get_standings("PL")
    for r in rows:
        if r["team"].lower() == team.lower():
            form = (r.get("form") or "")[-last_n:]
            return {"team": r["team"], "last_n": last_n, "form": form,
                    "points_per_game": round(_form_points(form) / max(len(form), 1), 2)}
    return {"team": team, "note": "team not found in tracked standings"}


def _form_points(form: str) -> int:
    return sum({"W": 3, "D": 1, "L": 0}.get(c, 0) for c in form.upper())
