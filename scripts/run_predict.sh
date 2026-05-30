#!/usr/bin/env bash
# Quick end-to-end prediction (+ LLM briefing) for one fixture.
#   ./scripts/run_predict.sh Arsenal Chelsea 31
# Falls back to mock LLM + heuristic if Ollama/model are absent.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv

HOME_T="${1:-Arsenal}"; AWAY_T="${2:-Chelsea}"; MD="${3:-31}"
c_blue "==> Predicting $HOME_T vs $AWAY_T (matchday $MD)"
python - "$HOME_T" "$AWAY_T" "$MD" <<'PY'
import json, sys
from match_predictor.src.predict import predict
home, away, md = sys.argv[1], sys.argv[2], int(sys.argv[3])
print(json.dumps(predict(home, away, md), indent=2))
PY
