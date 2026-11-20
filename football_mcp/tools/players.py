"""Player stats / comparison tools."""

from __future__ import annotations

from shared import football_data
from shared.security import sanitize_name


def get_player_stats(player_name: str, season: int | None = None) -> dict:
    """Return statistics for a sanitized player name.

    Args:
        player_name: Player name to look up.
        season: Optional season start year.

    Returns:
        Statistics returned by the selected data source.

    Raises:
        ValueError: If the player name contains unsafe characters.
    """
    player_name = sanitize_name(player_name)  # blocks traversal/URL/control chars
    return football_data.get_player_stats(player_name, season)


def compare_players(player1: str, player2: str, season: int | None = None) -> dict:
    """Compare tracked statistics for two players.

    Args:
        player1: First player name.
        player2: Second player name.
        season: Optional season start year.

    Returns:
        Both player records and a mapping of comparable metrics.

    Raises:
        ValueError: If either player name contains unsafe characters.
    """
    player1, player2 = sanitize_name(player1), sanitize_name(player2)
    a = football_data.get_player_stats(player1, season)
    b = football_data.get_player_stats(player2, season)
    metrics = ["goals", "assists", "xg", "xa", "minutes", "rating"]
    comparison = {m: {player1: a.get(m), player2: b.get(m)} for m in metrics if m in a or m in b}
    return {"player1": a, "player2": b, "comparison": comparison}


def search_player(query: str) -> dict:
    """Fuzzy search across tracked players."""
    from rapidfuzz import process

    query = sanitize_name(query)
    pool = football_data._MOCK_PLAYERS  # tracked set; grows with the scraper
    names = {v["player"]: k for k, v in pool.items()}
    matches = process.extract(query, list(names.keys()), limit=5)
    return {"query": query, "matches": [{"player": n, "score": s} for n, s, _ in matches]}
