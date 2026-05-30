#!/usr/bin/env bash
# Pull the Ollama models the projects expect. Run 'ollama serve' first.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

have ollama || { c_red "ollama not installed — brew install ollama"; exit 1; }

MODELS=("${@:-llama3.1:8b mistral:7b qwen2.5:14b}")
c_blue "==> Pulling Ollama models: ${MODELS[*]}"
c_yellow "    (18GB RAM: don't run all three at once; the harness loads one at a time.)"
for m in ${MODELS[*]}; do
  c_blue "--> ollama pull $m"
  ollama pull "$m"
done
c_green "==> Models pulled. Verify with: ollama list"
