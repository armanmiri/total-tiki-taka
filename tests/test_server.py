"""Smoke tests for the MCP server module (import + catalogue, no transport)."""

from football_mcp import server


def test_server_imports_and_registers_expected_tools():
    assert server.mcp is not None  # FastMCP instance constructed at import
    assert len(server.TOOL_NAMES) == 11
    assert "predict_match" in server.TOOL_NAMES
    assert "get_odds_movement" in server.TOOL_NAMES


def test_traced_helper_passes_kwargs_through():
    # _traced should call the underlying fn with the same kwargs and return it.
    out = server._traced("unit", lambda **kw: kw, a=1, b="x")
    assert out == {"a": 1, "b": "x"}
