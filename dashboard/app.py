"""FastAPI app powering the local observability dashboard.

    uvicorn dashboard.app:app --port 8050     (or ./scripts/run_dashboard.sh)

Read-only: it surfaces the on-device log store, the eval leaderboard, the
red-team report, and the status of optional integrations. No auth — bind to
localhost only (it's a local dev dashboard).
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from shared import logsink
from shared.config import REPO_ROOT, settings

app = FastAPI(title="total-tiki-taka observability", version="0.1.0")

STATIC = Path(__file__).resolve().parent / "static"
SAMPLE = Path(__file__).resolve().parent / "sample_data"
RESULTS = REPO_ROOT / "llm_eval" / "results"


def _read_text(path: Path) -> str | None:
    try:
        return path.read_text()
    except Exception:
        return None


def _read_json(path: Path):
    """Read a JSON file, returning ``None`` when it is unavailable or invalid.

    Args:
        path: File to parse.

    Returns:
        The decoded JSON value, or ``None`` when reading or parsing fails.
    """
    try:
        return json.loads(path.read_text())
    except Exception:
        return None


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    """The Observability Dashboard (operator surface)."""
    return (STATIC / "index.html").read_text()


@app.get("/chat", response_class=HTMLResponse)
def chat() -> str:
    """The Football AI Chat (end-user surface; mock router until the chat
    backend lands — see design_handoff README)."""
    return (STATIC / "chat.html").read_text()


@app.get("/home", response_class=HTMLResponse)
def home() -> str:
    """Landing / hub page linking both surfaces."""
    return (STATIC / "home.html").read_text()


def _sample_events() -> list[dict]:
    out = []
    try:
        for line in (SAMPLE / "events.jsonl").read_text().splitlines():
            if line.strip():
                out.append(json.loads(line))
    except Exception:
        return []
    out.reverse()  # newest-first, matching logsink.read_recent
    return out


@app.get("/api/summary")
def summary() -> JSONResponse:
    """Return runtime configuration, logsink statistics, and integrations."""
    try:
        from llm_eval.integrations import available as integ_available

        integrations = integ_available()
    except Exception:
        integrations = {}
    stats = logsink.stats()
    sample_mode = stats.get("total", 0) == 0
    if sample_mode:
        ev = _sample_events()
        by: dict = {}
        for e in ev:
            by[e.get("type", "?")] = by.get(e.get("type", "?"), 0) + 1
        stats = {"total": len(ev), "by_type": by}
    return JSONResponse(
        {
            "deploy_env": settings.deploy_env,
            "langfuse_enabled": settings.langfuse_enabled,
            "langfuse_host": settings.langfuse_host,
            "log_dir": str(settings.log_dir),
            "log_stats": stats,
            "sample_mode": sample_mode,
            "integrations": integrations,
        }
    )


@app.get("/api/events")
def events(limit: int = 200, type: str | None = None) -> JSONResponse:
    """Return recent live events or bundled sample events.

    Args:
        limit: Maximum number of events to return.
        type: Optional event type filter.

    Returns:
        The selected event records as JSON.
    """
    live = logsink.read_recent(limit=limit, event_type=type)
    if live:
        return JSONResponse(live)
    sample = _sample_events()
    if type:
        sample = [e for e in sample if e.get("type") == type]
    return JSONResponse(sample[:limit])


@app.get("/api/leaderboard")
def leaderboard() -> JSONResponse:
    """Return the latest evaluation leaderboard and summary."""
    md = _read_text(RESULTS / "leaderboard.md") or _read_text(SAMPLE / "leaderboard.md")
    summ = _read_json(RESULTS / "summary.json") or _read_json(SAMPLE / "summary.json")
    return JSONResponse({"markdown": md, "summary": summ})


@app.get("/api/redteam")
def redteam() -> JSONResponse:
    """Return available red-team reports and the Markdown summary."""
    reports = {}
    for f in RESULTS.glob("redteam_*.json"):
        reports[f.stem] = _read_json(f)
    md = _read_text(RESULTS / "redteam_report.md") or _read_text(SAMPLE / "redteam_report.md")
    return JSONResponse({"markdown": md, "reports": reports})


@app.get("/health")
def health() -> dict:
    """Report that the dashboard process is responding."""
    return {"status": "ok", "deploy_env": settings.deploy_env}


# Serve the static UI assets (JS/CSS/fonts). Mounted LAST so the API routes and
# page routes above take precedence. Relative /api/* URLs in the UI mean this
# works unchanged in every deployment (local docker + AWS Fargate).
app.mount("/", StaticFiles(directory=str(STATIC), html=True), name="ui")
