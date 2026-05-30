"""Expected-goals (xG) tools."""

from __future__ import annotations

from shared import football_data


def get_xg_data(team: str, season: int | None = None) -> dict:
    return football_data.get_xg_data(team, season)


def get_season_xg(team: str, season: int | None = None) -> dict:
    data = football_data.get_xg_data(team, season)
    if "xg_for" in data:
        data = {**data, "xg_difference": round(data["xg_for"] - data["xg_against"], 2)}
    return data
