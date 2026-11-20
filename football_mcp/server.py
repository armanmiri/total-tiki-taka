"""football-mcp MCP server.

Registers Premier League / UCL data tools plus the cross-project
``predict_match`` tool (backed by match_predictor). Every tool call opens a
Langfuse trace so MCP usage is observable alongside the eval harness.

Run:
    football-mcp                 # stdio transport (for Claude Desktop)
    football-mcp --dry-run       # mocked data, no API keys / network
    python -m football_mcp.server --list   # print the tool catalogue
"""

from __future__ import annotations

import argparse
import logging
import os

from mcp.server.fastmcp import FastMCP

from shared.config import settings
from shared.observability import flush, trace

log = logging.getLogger("football_ai.mcp")

mcp = FastMCP("football-mcp")


def _traced(tool_name: str, fn, /, **kwargs):
    with trace(f"mcp.{tool_name}", tags=["football-mcp", tool_name], metadata=kwargs):
        return fn(**kwargs)


# --------------------------------------------------------------------------- #
# Tool registrations. Type hints + docstrings become the JSON schema the LLM
# sees, so they are written for the model, not just for humans.
# --------------------------------------------------------------------------- #
@mcp.tool()
def get_fixtures(league: str = "PL", matchday: int | None = None) -> dict:
    """Upcoming fixtures for a league (PL or UCL) with dates, venues, kickoff.

    Args:
        league: Competition code — "PL" (Premier League) or "UCL".
        matchday: Optional matchday number to filter to.
    """
    from football_mcp.tools import fixtures

    return _traced("get_fixtures", fixtures.get_fixtures, league=league, matchday=matchday)


@mcp.tool()
def get_results(league: str = "PL", team: str | None = None, last_n: int = 5) -> dict:
    """Recent results — scores and fixtures, optionally filtered to a team."""
    from football_mcp.tools import fixtures

    return _traced("get_results", fixtures.get_results, league=league, team=team, last_n=last_n)


@mcp.tool()
def get_standings(league: str = "PL", season: int | None = None) -> dict:
    """Full league table: position, played, points, goal difference, form."""
    from football_mcp.tools import standings

    return _traced("get_standings", standings.get_standings, league=league, season=season)


@mcp.tool()
def get_form(team: str, last_n: int = 5) -> dict:
    """A team's recent form (W/D/L) and points-per-game over the last N games."""
    from football_mcp.tools import standings

    return _traced("get_form", standings.get_form, team=team, last_n=last_n)


@mcp.tool()
def get_player_stats(player_name: str, season: int | None = None) -> dict:
    """Goals, assists, xG, xA, minutes and rating for a player."""
    from football_mcp.tools import players

    return _traced(
        "get_player_stats", players.get_player_stats, player_name=player_name, season=season
    )


@mcp.tool()
def compare_players(player1: str, player2: str, season: int | None = None) -> dict:
    """Side-by-side stat comparison of two players across a season."""
    from football_mcp.tools import players

    return _traced(
        "compare_players", players.compare_players, player1=player1, player2=player2, season=season
    )


@mcp.tool()
def search_player(query: str) -> dict:
    """Fuzzy-search tracked players by name."""
    from football_mcp.tools import players

    return _traced("search_player", players.search_player, query=query)


@mcp.tool()
def get_xg_data(team: str, season: int | None = None) -> dict:
    """xG for/against and over/under-performance vs xG for a team."""
    from football_mcp.tools import xg

    return _traced("get_xg_data", xg.get_xg_data, team=team, season=season)


@mcp.tool()
def get_odds(fixture_id: int) -> dict:
    """Current odds for a fixture, with overround-removed implied probabilities."""
    from football_mcp.tools import odds

    return _traced("get_odds", odds.get_odds, fixture_id=fixture_id)


@mcp.tool()
def get_odds_movement(fixture_id: int, threshold_pct: float = 5.0) -> dict:
    """Line movement since opening; flags any market moving more than threshold."""
    from football_mcp.tools import odds

    return _traced(
        "get_odds_movement",
        odds.get_odds_movement,
        fixture_id=fixture_id,
        threshold_pct=threshold_pct,
    )


@mcp.tool()
def predict_match(home_team: str, away_team: str, matchday: int | None = None) -> dict:
    """Predict a match outcome (home/draw/away probabilities) + a written
    pre-match briefing. Backed by the match-predictor XGBoost model and a local
    LLM reasoning layer. Falls back to a heuristic if no trained model exists.
    """
    from match_predictor.src.predict import predict

    return _traced(
        "predict_match", predict, home_team=home_team, away_team=away_team, matchday=matchday
    )


TOOL_NAMES = [
    "get_fixtures",
    "get_results",
    "get_standings",
    "get_form",
    "get_player_stats",
    "compare_players",
    "search_player",
    "get_xg_data",
    "get_odds",
    "get_odds_movement",
    "predict_match",
]


def main() -> None:
    """Parse CLI flags and start or describe the MCP server."""
    parser = argparse.ArgumentParser(description="football-mcp MCP server")
    parser.add_argument(
        "--dry-run", action="store_true", help="Use mocked data — no API keys or network required."
    )
    parser.add_argument("--list", action="store_true", help="List tools and exit.")
    args = parser.parse_args()

    logging.basicConfig(level=settings.log_level)

    if args.dry_run:
        os.environ["DRY_RUN"] = "true"
        settings.dry_run = True
        log.info("Running in --dry-run mode (mocked data).")

    if args.list:
        print(f"football-mcp v0.1.0 — {len(TOOL_NAMES)} tools:")
        for name in TOOL_NAMES:
            print(f"  - {name}")
        flush()
        return

    try:
        mcp.run()  # stdio transport
    finally:
        flush()


if __name__ == "__main__":
    main()
