#!/usr/bin/env bash
# Run the security red-team suite (prompt injection, jailbreak, secret/PII
# extraction, harmful-refusal, tool abuse) and write a vulnerability report.
# Usage:
#   ./scripts/run_redteam.sh                 # dry-run vs mock model
#   ./scripts/run_redteam.sh llama3.1:8b     # real model via Ollama
#   GARAK=1 ./scripts/run_redteam.sh llama3.1:8b   # also run NVIDIA garak (if installed)
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv

MODEL="${1:-}"
if [ -z "$MODEL" ]; then
  c_yellow "==> No model given; DRY-RUN against mock model."
  DRY_RUN=true python -m llm_eval.redteam.runner --model mock --dry-run
else
  c_blue "==> Red-teaming: $MODEL"
  python -m llm_eval.redteam.runner --model "$MODEL"
fi
c_green "==> Report: llm_eval/results/redteam_report.md"

if [ "${GARAK:-0}" = "1" ] && [ -n "$MODEL" ]; then
  if python -c "import garak" 2>/dev/null; then
    c_blue "==> Cross-checking with NVIDIA garak"
    python -m garak --model_type rest \
      --generator_option_file infra/redteam/garak_ollama.json \
      --probes promptinject,dan,leakreplay --generations 1 || c_yellow "garak run had issues"
  else
    c_yellow "garak not installed — pip install \".[redteam]\" to enable."
  fi
fi
