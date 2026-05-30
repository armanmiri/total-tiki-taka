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
