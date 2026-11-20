"""Tests for the shared layer: config, LLM client routing, observability no-op."""

from shared.config import Settings
from shared.llm import (
    MockClient,
    OllamaClient,
    OpenAICompatibleClient,
    get_llm,
)


def test_settings_defaults_to_local():
    s = Settings()
    assert s.deploy_env == "local"
    assert s.is_aws is False
    assert s.langfuse_enabled is False  # no keys by default


def test_langfuse_enabled_requires_both_keys():
    s = Settings(LANGFUSE_PUBLIC_KEY="pk", LANGFUSE_SECRET_KEY="sk")
    assert s.langfuse_enabled is True
    s2 = Settings(LANGFUSE_PUBLIC_KEY="pk")
    assert s2.langfuse_enabled is False


def test_get_llm_returns_mock_in_dry_run():
    # conftest forces dry_run=True
    client = get_llm()
    assert isinstance(client, MockClient)


def test_get_llm_mock_override():
    assert isinstance(get_llm(mock=True), MockClient)


def test_mock_client_is_deterministic_and_offline():
    c = MockClient("test")
    r1 = c.generate("hello world")
    r2 = c.generate("hello world")
    assert r1.text == r2.text
    assert r1.model == "test"


def test_ollama_client_constructs_without_network():
    # Constructing must not hit the network.
    c = OllamaClient(host="http://example:11434", model="llama3.1:8b")
    assert c.model == "llama3.1:8b"
    assert c.host == "http://example:11434"


def test_provider_override_selects_openai_compatible(monkeypatch):
    # With dry_run off and LLM_PROVIDER=openai_compatible, get_llm returns the
    # cloud client (the 'no local' free option) — constructed without network.
    from shared.config import settings

    monkeypatch.setattr(settings, "dry_run", False, raising=False)
    monkeypatch.setattr(settings, "llm_provider", "openai_compatible", raising=False)
    client = get_llm(model="llama-3.1-8b-instant")
    assert isinstance(client, OpenAICompatibleClient)
    assert client.model == "llama-3.1-8b-instant"


def test_provider_defaults_to_ollama_when_local(monkeypatch):
    from shared.config import settings

    monkeypatch.setattr(settings, "dry_run", False, raising=False)
    monkeypatch.setattr(settings, "llm_provider", None, raising=False)
    monkeypatch.setattr(settings, "deploy_env", "local", raising=False)
    assert isinstance(get_llm(), OllamaClient)


def test_observability_trace_is_noop_when_disabled():
    from shared.observability import trace

    with trace("unit-test") as t:
        gen = t.generation(name="x", model="m", input="i")
        gen.end(output="o")
        t.score(name="s", value=1.0)  # must not raise
