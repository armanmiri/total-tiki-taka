"""Expected-goals (xG) tools."""

from __future__ import annotations

from shared import football_data


def get_xg_data(team: str, season: int | None = None) -> dict:
    """Return expected-goals statistics for a team.

    Args:
        team: Team name to look up.
        season: Optional season start year.

    Returns:
        The available expected-goals data.
    """
    return football_data.get_xg_data(team, season)


def get_season_xg(team: str, season: int | None = None) -> dict:
    """Return a team's expected-goals data with its difference when present.

    Args:
        team: Team name to look up.
        season: Optional season start year.

    Returns:
        Expected-goals values and an optional for-minus-against difference.
    """
    data = football_data.get_xg_data(team, season)
    if "xg_for" in data:
        data = {**data, "xg_difference": round(data["xg_for"] - data["xg_against"], 2)}
    return data
