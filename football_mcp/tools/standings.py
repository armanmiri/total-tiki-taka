"""Standings / league table tools."""

from __future__ import annotations

from shared import football_data


def get_standings(league: str = "PL", season: int | None = None) -> dict:
    """Return standings rows and their competition metadata.

    Args:
        league: Competition code, such as ``PL``.
        season: Optional season start year.

    Returns:
        A mapping containing league, season, and table rows.
    """
    rows = football_data.get_standings(league, season)
    return {"league": league.upper(), "season": season, "table": rows}


def get_form(team: str, last_n: int = 5) -> dict:
    """Derive a team's recent form when the source has usable results.

    Args:
        team: Team name to find in the standings.
        last_n: Maximum number of recent results to include.

    Returns:
        Team form and points per game, or a note if data is unavailable.
    """
    if last_n <= 0:
        return {"team": team, "note": "last_n must be positive"}
    rows = football_data.get_standings("PL")
    for r in rows:
        if r["team"].lower() == team.lower():
            form = (r.get("form") or "")[-last_n:]
            valid_form = "".join(result for result in form.upper() if result in "WDL")
            points = _form_points(valid_form)
            return {
                "team": r["team"],
                "last_n": last_n,
                "form": form,
                "points_per_game": (
                    round(points / len(valid_form), 2)
                    if valid_form and points is not None
                    else None
                ),
            }
    return {"team": team, "note": "team not found in tracked standings"}


def _form_points(form: str) -> int | None:
    """Sum points for recognized results, or report no usable results."""
    values = {"W": 3, "D": 1, "L": 0}
    points = [values[c] for c in form.upper() if c in values]
    return sum(points) if points else None
