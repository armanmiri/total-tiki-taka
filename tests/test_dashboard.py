"""Dashboard helper tests (no server is started — import + helpers only)."""

from pathlib import Path

from dashboard import app as dash


def test_static_index_exists():
    assert (dash.STATIC / "index.html").exists()


def test_read_json_missing_returns_none(tmp_path):
    assert dash._read_json(tmp_path / "nope.json") is None


def test_read_text_roundtrip(tmp_path):
    p = tmp_path / "x.md"
    p.write_text("# hello")
    assert dash._read_text(p) == "# hello"


def test_app_is_constructed():
    # FastAPI instance built at import time without binding a port.
    assert dash.app.title.startswith("total-tiki-taka")
    assert isinstance(dash.STATIC, Path)


def test_sample_data_files_present():
    assert (dash.SAMPLE / "events.jsonl").exists()
    assert (dash.SAMPLE / "leaderboard.md").exists()
    assert (dash.SAMPLE / "redteam_report.md").exists()


def test_sample_events_parse_and_reverse():
    ev = dash._sample_events()
    assert len(ev) > 5
    # newest-first ordering (descending timestamps)
    ts = [e.get("ts", 0) for e in ev]
    assert ts == sorted(ts, reverse=True)


def test_wired_ui_bundle_present():
    # The Bally-design React UI + live-data wiring are in place.
    for rel in [
        "index.html",
        "chat.html",
        "home.html",
        "tokens.css",
        "obs/obs-app.jsx",
        "obs/obs-live.js",
        "obs/obs-views.jsx",
        "obs/obs-data.js",
        "chat/chat-app.jsx",
    ]:
        assert (dash.STATIC / rel).exists(), f"missing UI asset: {rel}"


def test_obs_live_wires_relative_api():
    # The wiring layer must call the relative /api/* endpoints (works in every
    # deployment) and define the boot hook the app awaits before render.
    src = (dash.STATIC / "obs" / "obs-live.js").read_text()
    for token in ["/api/summary", "/api/leaderboard", "/api/redteam", "/api/events", "OBS_BOOT"]:
        assert token in src
