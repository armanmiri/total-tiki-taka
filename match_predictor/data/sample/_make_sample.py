"""Generate the deterministic sample matches CSV without network access.

The fixture follows the exact schema expected by train.py and is seeded so
training and prediction can run offline and reproduce the same data.

    python match_predictor/data/sample/_make_sample.py
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

OUTPUT_PATH = Path(__file__).resolve().parent / "matches.csv"
BASE_ELO = 1500
DRAW_BASE_PROBABILITY = 0.30
DRAW_STRENGTH_ADJUSTMENT = 0.18
ELO_K_FACTOR = 20.0
ELO_SCALE = 400
HOME_ADVANTAGE = 0.25
MATCH_COUNT = 240
MIN_DRAW_PROBABILITY = 0.12
ODDS_MARGIN = 1.06

FEATURE_ORDER = [
    "home_ppg_5",
    "away_ppg_5",
    "home_xg_for",
    "home_xg_against",
    "away_xg_for",
    "away_xg_against",
    "home_xg_diff",
    "away_xg_diff",
    "implied_home",
    "implied_draw",
    "implied_away",
    "home_elo",
    "away_elo",
    "elo_diff",
    "matchday",
]
TEAMS = [
    "Arsenal",
    "Man City",
    "Liverpool",
    "Chelsea",
    "Tottenham",
    "Man United",
    "Newcastle",
    "Aston Villa",
    "Brighton",
    "West Ham",
]


def _match_probabilities(home_elo: float, away_elo: float) -> tuple[float, float, float]:
    """Estimate normalized home, draw, and away outcome probabilities.

    Args:
        home_elo: Pre-match home-team rating.
        away_elo: Pre-match away-team rating.

    Returns:
        Probabilities for home win, draw, and away win, in that order.
    """
    strength_diff = (home_elo - away_elo) / ELO_SCALE + HOME_ADVANTAGE
    home_probability = 1 / (1 + 10 ** (-strength_diff))
    away_probability = 1 / (1 + 10**strength_diff)
    draw_probability = max(
        MIN_DRAW_PROBABILITY,
        DRAW_BASE_PROBABILITY - abs(strength_diff) * DRAW_STRENGTH_ADJUSTMENT,
    )
    probability_total = home_probability + draw_probability + away_probability
    return (
        home_probability / probability_total,
        draw_probability / probability_total,
        away_probability / probability_total,
    )


def _simulate_match(
    rng: random.Random, elo: dict[str, float], match_index: int
) -> dict[str, str | float | int]:
    """Simulate one match and update team ratings after its result.

    Args:
        rng: Seeded random generator for reproducibility.
        elo: Mutable team rating map updated after the simulated match.
        match_index: Zero-based match number used to assign date and matchday.

    Returns:
        One row in the training dataset schema.
    """
    home, away = rng.sample(TEAMS, 2)
    home_elo, away_elo = elo[home], elo[away]
    home_probability, draw_probability, away_probability = _match_probabilities(home_elo, away_elo)

    sample = rng.random()
    result = (
        0
        if sample < home_probability
        else (1 if sample < home_probability + draw_probability else 2)
    )
    implied = {
        "home": round(home_probability * ODDS_MARGIN, 4),
        "draw": round(draw_probability * ODDS_MARGIN, 4),
        "away": round(away_probability * ODDS_MARGIN, 4),
    }
    home_xg_for = round(rng.uniform(1.0, 2.4), 2)
    home_xg_against = round(rng.uniform(0.7, 1.8), 2)
    away_xg_for = round(rng.uniform(1.0, 2.4), 2)
    away_xg_against = round(rng.uniform(0.7, 1.8), 2)

    row: dict[str, str | float | int] = {
        "date": f"2023-{(match_index % 9) + 1:02d}-{(match_index % 27) + 1:02d}",
        "home_team": home,
        "away_team": away,
        "home_ppg_5": round(rng.uniform(0.8, 2.6), 2),
        "away_ppg_5": round(rng.uniform(0.8, 2.6), 2),
        "home_xg_for": home_xg_for,
        "home_xg_against": home_xg_against,
        "away_xg_for": away_xg_for,
        "away_xg_against": away_xg_against,
        "home_xg_diff": round(home_xg_for - home_xg_against, 2),
        "away_xg_diff": round(away_xg_for - away_xg_against, 2),
        "implied_home": implied["home"],
        "implied_draw": implied["draw"],
        "implied_away": implied["away"],
        "home_elo": round(home_elo, 1),
        "away_elo": round(away_elo, 1),
        "elo_diff": round(home_elo - away_elo, 1),
        "matchday": match_index // 5 + 1,
        "result": result,
    }

    expected_home = 1 / (1 + 10 ** ((away_elo - home_elo) / ELO_SCALE))
    actual_home = {0: 1.0, 1: 0.5, 2: 0.0}[result]
    elo[home] = home_elo + ELO_K_FACTOR * (actual_home - expected_home)
    elo[away] = away_elo - ELO_K_FACTOR * (actual_home - expected_home)
    return row


def _build_rows(rng: random.Random) -> list[dict[str, str | float | int]]:
    """Generate the complete reproducible match dataset.

    Args:
        rng: Seeded random generator shared by every simulated match.

    Returns:
        Dataset rows in chronological simulation order.
    """
    elo = {team: BASE_ELO + (len(TEAMS) - index) * 18 for index, team in enumerate(TEAMS)}
    return [_simulate_match(rng, elo, index) for index in range(MATCH_COUNT)]


def _write_rows(rows: list[dict[str, str | float | int]]) -> None:
    """Write generated match rows using the training schema.

    Args:
        rows: Match data rows to write.

    Returns:
        None.
    """
    columns = ["date", "home_team", "away_team", *FEATURE_ORDER, "result"]
    with OUTPUT_PATH.open("w", newline="") as output_file:
        writer = csv.DictWriter(output_file, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    """Generate and write the deterministic sample dataset.

    Returns:
        None.
    """
    rows = _build_rows(random.Random(42))
    _write_rows(rows)
    print(f"Wrote {len(rows)} sample matches -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
