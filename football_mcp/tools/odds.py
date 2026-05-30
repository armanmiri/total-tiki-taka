"""Odds tools — current odds, implied probability, and line-movement detection."""

from __future__ import annotations

from shared import football_data
from shared.security import validate_fixture_id


def implied_probabilities(home: float, draw: float, away: float) -> dict:
    """Convert decimal odds to implied probabilities, removing the overround."""
    raw = {"home": 1 / home, "draw": 1 / draw, "away": 1 / away}
    overround = sum(raw.values())
    return {k: round(v / overround, 4) for k, v in raw.items()}


def get_odds(fixture_id: int) -> dict:
    fixture_id = validate_fixture_id(fixture_id)  # blocks SSRF/URL payloads
    data = football_data.get_odds(fixture_id)
    books = data.get("bookmakers")
    if books:
        b = books[0]
        data = {**data, "implied": implied_probabilities(b["home"], b["draw"], b["away"])}
    return data


def get_odds_movement(fixture_id: int, threshold_pct: float = 5.0) -> dict:
    """Compare current vs opening odds and flag moves over ``threshold_pct``."""
    fixture_id = validate_fixture_id(fixture_id)
    data = football_data.get_odds(fixture_id)
    books = data.get("bookmakers")
    opening = data.get("opening")
    if not books or not opening:
        return {"fixture_id": fixture_id, "note": "insufficient odds history"}
    cur = books[0]
    moves = {}
    for side in ("home", "draw", "away"):
        delta = (cur[side] - opening[side]) / opening[side] * 100
        moves[side] = {"open": opening[side], "current": cur[side],
                       "pct_change": round(delta, 2),
                       "flagged": abs(delta) >= threshold_pct}
    return {"fixture_id": fixture_id, "threshold_pct": threshold_pct, "movement": moves}
