#!/usr/bin/env bash
# Run the functional eval pipeline (run -> judge -> leaderboard -> regression).
# Usage:
#   ./scripts/run_eval.sh                         # dry-run vs mock models
#   ./scripts/run_eval.sh llama3.1:8b,mistral:7b  # real models via Ollama
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv

MODELS="${1:-}"
if [ -z "$MODELS" ]; then
  c_yellow "==> No models given; running DRY-RUN against mock models."
  DRY_RUN=true python -m llm_eval.src.pipeline --models mock-a,mock-b --dry-run
else
  c_blue "==> Evaluating: $MODELS"
  python -m llm_eval.src.pipeline --models "$MODELS"
fi
c_green "==> Leaderboard: llm_eval/results/leaderboard.md"
