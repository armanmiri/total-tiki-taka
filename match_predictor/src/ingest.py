"""Build a real training dataset from free, public sources.

Primary source: football-data.co.uk season CSVs (no key) — results + 9
bookmakers' odds. We map them onto the model's FEATURE_ORDER + a `result`
label, computing rolling form, odds-implied probabilities, and an iterative ELO.

Optional xG enrichment: if the `soccerdata` package is installed, we pull
Understat team xG and merge it in. If it is unavailable, xG columns remain
missing so downstream consumers can distinguish unavailable data from zero.

    python -m match_predictor.src.ingest --seasons 1920,2021,2122,2223,2324
    # writes match_predictor/data/processed/matches.csv

This downloads data, so run it on your run machine (not the dev laptop).
"""

from __future__ import annotations

import argparse
import io
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any

from football_mcp.tools.odds import implied_probabilities
from match_predictor.src.features import FEATURE_ORDER

if TYPE_CHECKING:  # import only for type hints; pandas stays a lazy runtime import
    import pandas as pd

logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
PROCESSED = DATA_DIR / "processed" / "matches.csv"
FD_URL = "https://www.football-data.co.uk/mmz4281/{season}/{div}.csv"

DEFAULT_SEASONS = ["1920", "2021", "2122", "2223", "2324"]  # 5 PL seasons
RESULT_MAP = {"H": 0, "D": 1, "A": 2}


def _download_season(season: str, div: str = "E0") -> "pd.DataFrame":
    import httpx
    import pandas as pd

    url = FD_URL.format(season=season, div=div)
    resp = httpx.get(url, timeout=60, follow_redirects=True)
    resp.raise_for_status()
    df = pd.read_csv(io.StringIO(resp.text))
    df["__season"] = season
    return df


def _rolling_ppg(
    results_by_team: dict[str, list[int]],
    team: str,
    points: int,
    n: int = 5,
) -> float | None:
    """Add a result and return recent points per match when history exists.

    Args:
        results_by_team: Mutable points history keyed by team.
        team: Team whose history is updated.
        points: Points earned in the current match.
        n: Maximum prior results to include.

    Returns:
        Recent points per match, or ``None`` before any prior result exists.
    """
    hist = results_by_team.setdefault(team, [])
    last = hist[-n:]
    hist.append(points)
    if not last:
        return None
    return round(sum(last) / len(last), 3)


def _elo_update(elo: dict, home: str, away: str, result_code: int, k: float = 20.0):
    rh, ra = elo.get(home, 1500.0), elo.get(away, 1500.0)
    eh = 1 / (1 + 10 ** ((ra - rh) / 400))
    sh = {0: 1.0, 1: 0.5, 2: 0.0}[result_code]
    elo[home] = rh + k * (sh - eh)
    elo[away] = ra + k * ((1 - sh) - (1 - eh))
    return rh, ra  # pre-match ratings (no leakage)


def build(seasons: list[str], with_xg: bool = True) -> "pd.DataFrame":
    """Build a model-ready dataset from public football data.

    Args:
        seasons: Football-data season codes to download.
        with_xg: Whether to request optional Understat xG enrichment.

    Returns:
        A DataFrame with match metadata, model features, and outcome labels.
    """
    import pandas as pd

    frames = [_download_season(s) for s in seasons]
    raw = pd.concat(frames, ignore_index=True)
    raw["Date"] = pd.to_datetime(raw["Date"], dayfirst=True, errors="coerce")
    raw = raw.dropna(subset=["Date", "FTR", "HomeTeam", "AwayTeam"]).sort_values("Date")

    xg_lookup = _load_xg(seasons) if with_xg else {}

    rows = _build_rows(raw, xg_lookup)

    df = pd.DataFrame(rows)
    # Ensure every model feature column exists and is ordered.
    for col in FEATURE_ORDER:
        if col not in df.columns:
            df[col] = None
    return df[["date", "home_team", "away_team", *FEATURE_ORDER, "result"]]


def _build_rows(raw: "pd.DataFrame", xg_lookup: dict) -> list[dict[str, Any]]:
    """Convert raw match rows into chronologically updated feature records.

    Args:
        raw: Validated and date-sorted source matches.
        xg_lookup: Optional expected-goals lookup keyed by season and team.

    Returns:
        Model-ready match records in chronological order.
    """
    ppg_hist: dict[str, list[int]] = {}
    elo: dict[str, float] = {}
    md_count: dict[str, int] = {}
    rows = []
    for _, match in raw.iterrows():
        row = _build_row(match, ppg_hist, elo, md_count, xg_lookup)
        if row is not None:
            rows.append(row)
    return rows


def _build_row(
    match: Any,
    ppg_hist: dict[str, list[int]],
    elo: dict[str, float],
    md_count: dict[str, int],
    xg_lookup: dict,
) -> dict[str, Any] | None:
    """Build one feature record and update team history in match order.

    Args:
        match: Raw source row for one match.
        ppg_hist: Mutable points-per-game history by team.
        elo: Mutable team ratings.
        md_count: Mutable match count by season.
        xg_lookup: Optional expected-goals lookup.

    Returns:
        A feature record, or ``None`` when the result code is unsupported.
    """
    home, away = match["HomeTeam"], match["AwayTeam"]
    result_code = RESULT_MAP.get(match["FTR"])
    if result_code is None:
        return None

    home_ppg = _rolling_ppg(ppg_hist, home, {0: 3, 1: 1, 2: 0}[result_code])
    away_ppg = _rolling_ppg(ppg_hist, away, {0: 0, 1: 1, 2: 3}[result_code])
    home_elo, away_elo = _elo_update(elo, home, away, result_code)
    implied = _implied_odds(match)

    season = match["__season"]
    home_xg = xg_lookup.get((season, home), {})
    away_xg = xg_lookup.get((season, away), {})
    season_matchday = md_count.get(season, 0) // 10 + 1
    md_count[season] = md_count.get(season, 0) + 1

    return {
        "date": match["Date"].date().isoformat(),
        "home_team": home,
        "away_team": away,
        "home_ppg_5": home_ppg,
        "away_ppg_5": away_ppg,
        "home_xg_for": home_xg.get("xg_for"),
        "home_xg_against": home_xg.get("xg_against"),
        "away_xg_for": away_xg.get("xg_for"),
        "away_xg_against": away_xg.get("xg_against"),
        "home_xg_diff": _xg_difference(home_xg),
        "away_xg_diff": _xg_difference(away_xg),
        "implied_home": implied["home"],
        "implied_draw": implied["draw"],
        "implied_away": implied["away"],
        "home_elo": round(home_elo, 1),
        "away_elo": round(away_elo, 1),
        "elo_diff": round(home_elo - away_elo, 1),
        "matchday": season_matchday,
        "result": result_code,
    }


def _implied_odds(match: Any) -> dict[str, float | None]:
    """Parse bookmaker odds, preserving missing or malformed values as absent.

    Args:
        match: Raw source row containing Bet365 odds columns.

    Returns:
        Home, draw, and away implied probabilities, or ``None`` values when
        the source odds cannot be used.
    """
    try:
        return implied_probabilities(
            float(match["B365H"]), float(match["B365D"]), float(match["B365A"])
        )
    except (KeyError, ValueError, TypeError, ZeroDivisionError):
        return {"home": None, "draw": None, "away": None}


def _load_xg(seasons: list[str]) -> dict[tuple[str, str], dict[str, float]]:
    """Load season-team xG from Understat when the optional client is available.

    Args:
        seasons: Season codes to request.

    Returns:
        A lookup keyed by season and team. An empty lookup means no xG source
        was available; individual missing values remain absent.
    """
    try:
        import soccerdata as sd
    except ImportError:
        logger.warning(
            "soccerdata is unavailable; xG enrichment is omitted. "
            "Install the data extra to enable it."
        )
        return {}
    lookup: dict = {}
    try:
        us = sd.Understat(
            leagues="ENG-Premier League", seasons=[s[:2] + "-" + s[2:] for s in seasons]
        )
        team_xg = us.read_team_match_stats()  # per-match team xG
        agg = (
            team_xg.groupby(["season", "team"])
            .agg(xg_for=("xg", "sum"), xg_against=("xga", "sum"))
            .reset_index()
        )
        for _, r in agg.iterrows():
            season = str(r["season"]).replace("-", "")[:4]
            lookup[(season, r["team"])] = {
                "xg_for": float(r["xg_for"]),
                "xg_against": float(r["xg_against"]),
            }
    except Exception as exc:  # network/schema drift — degrade gracefully
        logger.warning("xG enrichment skipped; xG values will remain unavailable: %s", exc)
    return lookup


def _xg_difference(values: dict[str, float]) -> float | None:
    """Compute expected-goals difference only when both inputs are present.

    Args:
        values: Expected-goals fields for one team.

    Returns:
        For-minus-against difference, or ``None`` when either value is absent.
    """
    xg_for = values.get("xg_for")
    xg_against = values.get("xg_against")
    if xg_for is None or xg_against is None:
        return None
    return round(xg_for - xg_against, 2)


def main() -> None:
    """Parse options, download source data, and write the processed dataset."""
    parser = argparse.ArgumentParser(description="Build matches.csv from free public data")
    parser.add_argument(
        "--seasons",
        default=",".join(DEFAULT_SEASONS),
        help="football-data.co.uk season codes, e.g. 2223,2324",
    )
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
