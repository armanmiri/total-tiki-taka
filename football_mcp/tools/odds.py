"""Odds tools — current odds, implied probability, and line-movement detection."""

from __future__ import annotations

from shared import football_data
from shared.security import validate_fixture_id


def implied_probabilities(home: float, draw: float, away: float) -> dict:
    """Convert positive decimal odds to normalized implied probabilities.

    Args:
        home: Decimal odds for a home win.
        draw: Decimal odds for a draw.
        away: Decimal odds for an away win.

    Returns:
        Normalized probabilities keyed by outcome.

    Raises:
        ValueError: If an odds value is zero or negative.
    """
    if any(value <= 0 for value in (home, draw, away)):
        raise ValueError("Decimal odds must be positive")
    raw = {"home": 1 / home, "draw": 1 / draw, "away": 1 / away}
    overround = sum(raw.values())
    return {k: round(v / overround, 4) for k, v in raw.items()}


def get_odds(fixture_id: int) -> dict:
    """Return a fixture's odds with implied probabilities when available.

    Args:
        fixture_id: Positive provider fixture identifier.

    Returns:
        Odds data with an optional implied-probability mapping.

    Raises:
        ValueError: If the fixture identifier is invalid.
    """
    fixture_id = validate_fixture_id(fixture_id)  # blocks SSRF/URL payloads
    data = football_data.get_odds(fixture_id)
    books = data.get("bookmakers")
    if books:
        b = books[0]
        data = {**data, "implied": implied_probabilities(b["home"], b["draw"], b["away"])}
    return data


def get_odds_movement(fixture_id: int, threshold_pct: float = 5.0) -> dict:
    """Compare current and opening odds and flag large movements.

    Args:
        fixture_id: Positive provider fixture identifier.
        threshold_pct: Absolute percent change required to flag a movement.

    Returns:
        The per-outcome changes, or a note when odds history is missing.

    Raises:
        ValueError: If the fixture identifier is invalid.
    """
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
        moves[side] = {
            "open": opening[side],
            "current": cur[side],
            "pct_change": round(delta, 2),
            "flagged": abs(delta) >= threshold_pct,
        }
    return {"fixture_id": fixture_id, "threshold_pct": threshold_pct, "movement": moves}
