#!/usr/bin/env bash
# Launch the local observability dashboard (reads the on-device log store +
# eval/red-team results). Open http://localhost:8050
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv
PORT="${1:-8050}"
c_blue "==> Observability dashboard on http://localhost:${PORT}"
exec uvicorn dashboard.app:app --host 127.0.0.1 --port "$PORT" --reload
