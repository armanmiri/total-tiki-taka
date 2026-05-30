"""Shared pytest fixtures. Forces dry-run so the whole suite is offline."""

import os

import pytest


@pytest.fixture(autouse=True)
def _force_dry_run(monkeypatch):
    """Every test runs with mocked data and the offline LLM client.

    We set both the env var and the already-instantiated singleton's flag,
    because ``shared.config.settings`` is created at import time.
    """
    monkeypatch.setenv("DRY_RUN", "true")
    from shared.config import settings
    monkeypatch.setattr(settings, "dry_run", True, raising=False)
    monkeypatch.setattr(settings, "deploy_env", "local", raising=False)
    # Keep the suite hermetic: don't write to the on-device log store by default.
    # tests/test_logsink.py re-enables it against a tmp dir.
    monkeypatch.setattr(settings, "log_sink_enabled", False, raising=False)
    yield
