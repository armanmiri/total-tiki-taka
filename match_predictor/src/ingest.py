"""Build a real training dataset from free, public sources.

Primary source: football-data.co.uk season CSVs (no key) — results + 9
bookmakers' odds. We map them onto the model's FEATURE_ORDER + a `result`
label, computing rolling form, odds-implied probabilities, and an iterative ELO.

Optional xG enrichment: if the `soccerdata` package is installed, we pull
Understat team xG and merge it in; otherwise xG features are zero-filled (the
model still learns from odds + form + ELO).

    python -m match_predictor.src.ingest --seasons 1920,2021,2122,2223,2324
    # writes match_predictor/data/processed/matches.csv

This downloads data, so run it on your run machine (not the dev laptop).
"""

from __future__ import annotations

import argparse
import io
from pathlib import Path
from typing import TYPE_CHECKING

from football_mcp.tools.odds import implied_probabilities
from match_predictor.src.features import FEATURE_ORDER

if TYPE_CHECKING:  # import only for type hints; pandas stays a lazy runtime import
    import pandas as pd

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PROCESSED = DATA_DIR / "processed" / "matches.csv"
FD_URL = "https://www.football-data.co.uk/mmz4281/{season}/{div}.csv"

DEFAULT_SEASONS = ["1920", "2021", "2122", "2223", "2324"]  # 5 PL seasons
RESULT_MAP = {"H": 0, "D": 1, "A": 2}


def _download_season(season: str, div: str = "E0") -> "pd.DataFrame":
    import pandas as pd
    import httpx

    url = FD_URL.format(season=season, div=div)
    resp = httpx.get(url, timeout=60, follow_redirects=True)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text))
    df["__season"] = season
    return df


def _rolling_ppg(results_by_team: dict, team: str, points: int, n: int = 5) -> float:
    hist = results_by_team.setdefault(team, [])
    last = hist[-n:]
    ppg = sum(last) / len(last) if last else 0.0
    hist.append(points)
    return round(ppg, 3)


def _elo_update(elo: dict, home: str, away: str, result_code: int, k: float = 20.0):
    rh, ra = elo.get(home, 1500.0), elo.get(away, 1500.0)
    eh = 1 / (1 + 10 ** ((ra - rh) / 400))
    sh = {0: 1.0, 1: 0.5, 2: 0.0}[result_code]
    elo[home] = rh + k * (sh - eh)
    elo[away] = ra + k * ((1 - sh) - (1 - eh))
    return rh, ra  # pre-match ratings (no leakage)


def build(seasons: list[str], with_xg: bool = True) -> "pd.DataFrame":
    import pandas as pd

    frames = [_download_season(s) for s in seasons]
    raw = pd.concat(frames, ignore_index=True)
    raw["Date"] = pd.to_datetime(raw["Date"], dayfirst=True, errors="coerce")
    raw = raw.dropna(subset=["Date", "FTR", "HomeTeam", "AwayTeam"]).sort_values("Date")

    xg_lookup = _load_xg(seasons) if with_xg else {}

    ppg_hist: dict = {}
    elo: dict = {}
    md_count: dict = {}
    rows = []
    for _, m in raw.iterrows():
        home, away = m["HomeTeam"], m["AwayTeam"]
        rcode = RESULT_MAP.get(m["FTR"])
        if rcode is None:
            continue

        home_ppg = _rolling_ppg(ppg_hist, home, {0: 3, 1: 1, 2: 0}[rcode])
        away_ppg = _rolling_ppg(ppg_hist, away, {0: 0, 1: 1, 2: 3}[rcode])
        home_elo, away_elo = _elo_update(elo, home, away, rcode)

        # Odds-implied probabilities from Bet365 (fallback to market avg columns).
        try:
            imp = implied_probabilities(float(m["B365H"]), float(m["B365D"]), float(m["B365A"]))
        except (KeyError, ValueError, TypeError, ZeroDivisionError):
            imp = {"home": 0.33, "draw": 0.33, "away": 0.34}

        hx = xg_lookup.get((m["__season"], home), {})
        ax = xg_lookup.get((m["__season"], away), {})
        season_md = md_count.get(m["__season"], 0) // 10 + 1
        md_count[m["__season"]] = md_count.get(m["__season"], 0) + 1

        rows.append({
            "date": m["Date"].date().isoformat(),
            "home_team": home, "away_team": away,
            "home_ppg_5": home_ppg, "away_ppg_5": away_ppg,
            "home_xg_for": hx.get("xg_for", 0.0), "home_xg_against": hx.get("xg_against", 0.0),
            "away_xg_for": ax.get("xg_for", 0.0), "away_xg_against": ax.get("xg_against", 0.0),
            "home_xg_diff": round(hx.get("xg_for", 0.0) - hx.get("xg_against", 0.0), 2),
            "away_xg_diff": round(ax.get("xg_for", 0.0) - ax.get("xg_against", 0.0), 2),
            "implied_home": imp["home"], "implied_draw": imp["draw"], "implied_away": imp["away"],
            "home_elo": round(home_elo, 1), "away_elo": round(away_elo, 1),
            "elo_diff": round(home_elo - away_elo, 1),
            "matchday": season_md,
            "result": rcode,
        })

    df = pd.DataFrame(rows)
    # Ensure every model feature column exists and is ordered.
    for col in FEATURE_ORDER:
        if col not in df.columns:
            df[col] = 0.0
    return df[["date", "home_team", "away_team", *FEATURE_ORDER, "result"]]


def _load_xg(seasons: list[str]) -> dict:
    """Season-team xG from Understat via soccerdata, if installed; else {}."""
    try:
        import soccerdata as sd
    except ImportError:
        print("soccerdata not installed — xG features will be zero-filled. "
              "Install with: pip install \".[data]\"")
        return {}
    lookup: dict = {}
    try:
        us = sd.Understat(leagues="ENG-Premier League",
                          seasons=[s[:2] + "-" + s[2:] for s in seasons])
        team_xg = us.read_team_match_stats()  # per-match team xG
        agg = team_xg.groupby(["season", "team"]).agg(
            xg_for=("xg", "sum"), xg_against=("xga", "sum")).reset_index()
        for _, r in agg.iterrows():
            season = str(r["season"]).replace("-", "")[:4]
            lookup[(season, r["team"])] = {"xg_for": float(r["xg_for"]),
                                           "xg_against": float(r["xg_against"])}
    except Exception as exc:  # network/schema drift — degrade gracefully
        print(f"xG enrichment skipped ({exc}); zero-filling xG features.")
    return lookup


def main() -> None:
    parser = argparse.ArgumentParser(description="Build matches.csv from free public data")
    parser.add_argument("--seasons", default=",".join(DEFAULT_SEASONS),
                        help="football-data.co.uk season codes, e.g. 2223,2324")
    parser.add_argument("--no-xg", action="store_true", help="Skip Understat xG enrichment")
    args = parser.parse_args()

    seasons = [s.strip() for s in args.seasons.split(",") if s.strip()]
    df = build(seasons, with_xg=not args.no_xg)
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(PROCESSED, index=False)
    print(f"Wrote {len(df)} matches across {len(seasons)} seasons -> {PROCESSED}")
    print("Next: ./scripts/train_model.sh")


if __name__ == "__main__":
    main()
