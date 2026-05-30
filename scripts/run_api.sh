#!/usr/bin/env bash
# Run the match-predictor FastAPI service locally (without docker).
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv
c_blue "==> Starting predictor API on http://localhost:8000  (GET /health, POST /predict)"
exec uvicorn match_predictor.api.app:app --host 0.0.0.0 --port 8000 --reload
