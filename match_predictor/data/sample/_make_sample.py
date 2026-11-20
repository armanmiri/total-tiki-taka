"""Generate a small, deterministic sample matches.csv (no network).

Produces a realistic-looking dataset in the exact schema train.py expects, so
the whole project (training, prediction, eval) runs end-to-end offline without
downloading anything. NOT random-from-clock: fully seeded, so the committed
fixture is reproducible.

    python match_predictor/data/sample/_make_sample.py
"""

from __future__ import annotations

import csv
import random
from pathlib import Path

OUT = Path(__file__).resolve().parent / "matches.csv"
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


def main() -> None:
    rng = random.Random(42)  # deterministic
    base_elo = {t: 1500 + (len(TEAMS) - i) * 18 for i, t in enumerate(TEAMS)}
    elo = dict(base_elo)
    rows = []
    n = 240  # ~ a season+ of fixtures
    for i in range(n):
        home, away = rng.sample(TEAMS, 2)
        rh, ra = elo[home], elo[away]
        # True home-win prob from ELO + home advantage.
        diff = (rh - ra) / 400 + 0.25
        p_home = 1 / (1 + 10 ** (-diff))
        p_away = 1 / (1 + 10 ** (diff))
        p_draw = max(0.12, 0.30 - abs(diff) * 0.18)
        s = p_home + p_draw + p_away
        p_home, p_draw, p_away = p_home / s, p_draw / s, p_away / s
        r = rng.random()
        result = 0 if r < p_home else (1 if r < p_home + p_draw else 2)

        # Market odds ≈ true probs with a small margin + noise -> implied probs.
        margin = 1.06
        imp = {
            "home": round(p_home * margin, 4),
            "draw": round(p_draw * margin, 4),
            "away": round(p_away * margin, 4),
        }

        hx_for = round(rng.uniform(1.0, 2.4), 2)
        hx_ag = round(rng.uniform(0.7, 1.8), 2)
        ax_for = round(rng.uniform(1.0, 2.4), 2)
        ax_ag = round(rng.uniform(0.7, 1.8), 2)

        rows.append(
            {
                "date": f"2023-{(i % 9) + 1:02d}-{(i % 27) + 1:02d}",
                "home_team": home,
                "away_team": away,
                "home_ppg_5": round(rng.uniform(0.8, 2.6), 2),
                "away_ppg_5": round(rng.uniform(0.8, 2.6), 2),
                "home_xg_for": hx_for,
                "home_xg_against": hx_ag,
                "away_xg_for": ax_for,
                "away_xg_against": ax_ag,
                "home_xg_diff": round(hx_for - hx_ag, 2),
                "away_xg_diff": round(ax_for - ax_ag, 2),
                "implied_home": imp["home"],
                "implied_draw": imp["draw"],
                "implied_away": imp["away"],
                "home_elo": round(rh, 1),
                "away_elo": round(ra, 1),
                "elo_diff": round(rh - ra, 1),
                "matchday": i // 5 + 1,
                "result": result,
            }
        )

        # Update ELO post-match.
        k = 20.0
        eh = 1 / (1 + 10 ** ((ra - rh) / 400))
        sh = {0: 1.0, 1: 0.5, 2: 0.0}[result]
        elo[home] = rh + k * (sh - eh)
        elo[away] = ra + k * ((1 - sh) - (1 - eh))

    cols = ["date", "home_team", "away_team", *FEATURE_ORDER, "result"]
    with open(OUT, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} sample matches -> {OUT}")


if __name__ == "__main__":
    main()
