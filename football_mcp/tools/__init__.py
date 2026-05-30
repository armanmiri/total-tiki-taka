"""MCP tool implementations.

Each function here is pure data-access; the schema + registration lives in
``football_mcp.server``. Keeping them separate makes the tools unit-testable
without spinning up the MCP transport.
"""

from football_mcp.tools import fixtures, odds, players, standings, xg  # noqa: F401
