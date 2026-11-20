"""On-device structured log store — the local observability backbone.

Captures *every* event the system emits (LLM generations, MCP tool calls, eval
results, red-team verdicts, scores) as newline-delimited JSON under
``settings.log_dir`` (default ``var/logs/``). This means you keep a full,
queryable history on the machine even when Langfuse is disabled — which is what
the observability UI (``dashboard/``) reads.

Design:
  * append-only JSONL, one file per UTC day (``events-YYYY-MM-DD.jsonl``)
  * one event per line: {ts, type, name, tags, data}
  * import-safe and failure-safe — logging never raises into callers
  * disabled cleanly via LOG_SINK_ENABLED=false

This complements (does not replace) Langfuse: Langfuse is the rich trace UI;
this is the durable local raw store and the source for our lightweight UI.
"""

from __future__ import annotations

import json
import logging
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from shared.config import settings

log = logging.getLogger("football_ai.logsink")
_lock = threading.Lock()


def _today_file() -> Path:
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return Path(settings.log_dir) / f"events-{day}.jsonl"


def emit(
    event_type: str, name: str, *, data: dict[str, Any] | None = None, tags: list[str] | None = None
) -> None:
    """Append one event to today's JSONL file. Never raises."""
    if not settings.log_sink_enabled:
        return
    record = {
        "ts": time.time(),
        "iso": datetime.now(timezone.utc).isoformat(),
        "type": event_type,
        "name": name,
        "tags": tags or [],
        "deploy_env": settings.deploy_env,
        "data": data or {},
    }
    try:
        path = _today_file()
        with _lock:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, "a") as fh:
                fh.write(json.dumps(record, default=str) + "\n")
    except Exception:  # pragma: no cover - logging must never break callers
        log.debug("logsink emit failed", exc_info=True)


def read_recent(limit: int = 500, event_type: str | None = None) -> list[dict]:
    """Read recent events across daily files, newest first.

    Args:
        limit: Maximum event count to read.
        event_type: Optional event type filter.

    Returns:
        Matching event records. A missing log directory returns an empty list.
    """
    if limit <= 0:
        return []
    log_dir = Path(settings.log_dir)
    if not log_dir.exists():
        return []
    files = sorted(log_dir.glob("events-*.jsonl"), reverse=True)
    out: list[dict] = []
    for f in files:
        try:
            lines = f.read_text().splitlines()
        except Exception:  # pragma: no cover
            continue
        for line in reversed(lines):
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event_type and rec.get("type") != event_type:
                continue
            out.append(rec)
            if len(out) >= limit:
                return out
    return out


def stats() -> dict:
    """Aggregate persisted event counts by type for the dashboard.

    Returns:
        Total event count and counts grouped by event type.
    """
    counts: dict[str, int] = {}
    for rec in read_recent(limit=10000):
        counts[rec.get("type", "unknown")] = counts.get(rec.get("type", "unknown"), 0) + 1
    return {"total": sum(counts.values()), "by_type": counts}
