"""Tests for the on-device log store. Re-enables the sink against a tmp dir."""

import pytest

from shared import logsink


@pytest.fixture
def sink(tmp_path, monkeypatch):
    from shared.config import settings

    monkeypatch.setattr(settings, "log_sink_enabled", True, raising=False)
    monkeypatch.setattr(settings, "log_dir", tmp_path, raising=False)
    return tmp_path


def test_emit_writes_jsonl(sink):
    logsink.emit("trace", "predict_match", tags=["match-predictor"], data={"x": 1})
    files = list(sink.glob("events-*.jsonl"))
    assert len(files) == 1
    assert files[0].read_text().count("\n") == 1


def test_read_recent_newest_first(sink):
    logsink.emit("generation", "first", data={"i": 1})
    logsink.emit("generation", "second", data={"i": 2})
    recent = logsink.read_recent(limit=10)
    assert [r["name"] for r in recent][:2] == ["second", "first"]


def test_read_recent_filters_by_type(sink):
    logsink.emit("trace", "t1")
    logsink.emit("score", "s1", data={"value": 1.0})
    only_scores = logsink.read_recent(event_type="score")
    assert only_scores and all(r["type"] == "score" for r in only_scores)


def test_stats_counts_by_type(sink):
    logsink.emit("trace", "t")
    logsink.emit("score", "s1")
    logsink.emit("score", "s2")
    st = logsink.stats()
    assert st["total"] == 3
    assert st["by_type"]["score"] == 2


def test_emit_disabled_is_noop(tmp_path, monkeypatch):
    from shared.config import settings

    monkeypatch.setattr(settings, "log_sink_enabled", False, raising=False)
    monkeypatch.setattr(settings, "log_dir", tmp_path, raising=False)
    logsink.emit("trace", "ignored")
    assert list(tmp_path.glob("events-*.jsonl")) == []
