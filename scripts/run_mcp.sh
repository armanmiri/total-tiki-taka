#!/usr/bin/env bash
# Run the MCP server. Pass --dry-run for mocked data, --list to print the tools.
#   ./scripts/run_mcp.sh --list
#   ./scripts/run_mcp.sh --dry-run
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv
c_blue "==> football-mcp server (args: $*)"
exec python -m football_mcp.server "$@"
