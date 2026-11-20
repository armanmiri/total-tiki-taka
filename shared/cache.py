"""TTL disk cache shared by the data tools.

Wraps ``diskcache`` so every external API/scrape result can be memoized with a
per-category TTL (fixtures: 5 min, standings: 1 hour, historical: 24 h). Keeps
us inside the free-tier rate limits and makes the MCP server fast and offline-
friendly.
"""

from __future__ import annotations

from typing import Any, Callable

from diskcache import Cache

from shared.config import settings

# TTL presets (seconds) — referenced by the data tools.
TTL_FIXTURES = 5 * 60
TTL_STANDINGS = 60 * 60
TTL_HISTORICAL = 24 * 60 * 60

_cache = Cache(str(settings.cache_dir))


def cached(key: str, ttl: int, producer: Callable[[], Any]) -> Any:
    """Return cached value for ``key`` or compute+store it with ``ttl``."""
    if settings.dry_run:
        return producer()
    hit = _cache.get(key, default=_MISS)
    if hit is not _MISS:
        return hit
    value = producer()
    _cache.set(key, value, expire=ttl)
    return value


def clear() -> None:
    """Remove all entries from the shared disk cache."""
    _cache.clear()


_MISS = object()
