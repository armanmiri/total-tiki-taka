#!/usr/bin/env bash
# Preflight gap analysis: tells you exactly what is ready and what you still
# need to add before each capability will run for real on this Mac.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

ok()   { c_green "  [ OK ]  $*"; }
miss() { c_yellow "  [TODO]  $*"; }
bad()  { c_red   "  [FAIL]  $*"; }

c_blue "==> total-tiki-taka doctor — environment & readiness check"

echo; c_blue "Toolchain"
have python3 && ok "python3: $(python3 --version 2>&1)" || bad "python3 not found"
[ -d .venv ] && ok ".venv present" || miss ".venv missing — run ./scripts/bootstrap.sh"
have docker && ok "docker present" || miss "docker not found (needed for local Langfuse stack)"
have ollama && ok "ollama present" || miss "ollama not found (brew install ollama; needed for real local LLM)"
have terraform && ok "terraform present" || miss "terraform not found (only needed for AWS deploy)"
have openssl && ok "openssl present" || miss "openssl not found (needed to generate Langfuse secrets)"

echo; c_blue "Config files"
[ -f .env ] && ok ".env present" || miss ".env missing — cp .env.example .env"
[ -f infra/local/.env ] && ok "infra/local/.env present" || miss "infra/local/.env missing — run bootstrap"

echo; c_blue "API keys (optional — system falls back to mock data without them)"
# shellcheck disable=SC1091
[ -f .env ] && set -a && source .env 2>/dev/null && set +a || true
[ -n "${FOOTBALL_DATA_API_KEY:-}" ] && ok "FOOTBALL_DATA_API_KEY set" || miss "FOOTBALL_DATA_API_KEY blank — using MOCK fixtures/standings"
[ -n "${ODDS_API_KEY:-}" ] && ok "ODDS_API_KEY set" || miss "ODDS_API_KEY blank — using MOCK odds"
{ [ -n "${LANGFUSE_PUBLIC_KEY:-}" ] && [ -n "${LANGFUSE_SECRET_KEY:-}" ]; } && ok "Langfuse keys set — tracing ON" || miss "Langfuse keys blank — tracing is a no-op"

echo; c_blue "Data & models"
[ -f match_predictor/data/processed/matches.csv ] && ok "real training data present" || miss "no matches.csv — train.py will SYNTHESIZE data"
[ -f match_predictor/models/xgb_v1.pkl ] && ok "trained model present" || miss "no xgb_v1.pkl — predict.py uses HEURISTIC fallback"
if have ollama; then
  for m in llama3.1:8b mistral:7b qwen2.5:14b; do
    ollama list 2>/dev/null | grep -q "${m%%:*}" && ok "ollama model ~$m available" || miss "ollama model $m not pulled — ./scripts/pull_models.sh"
  done
fi

echo; c_blue "Service reachability"
curl -sf -m 2 http://localhost:11434/api/tags >/dev/null 2>&1 && ok "Ollama serving on :11434" || miss "Ollama not serving — run 'ollama serve'"
curl -sf -m 2 http://localhost:3000 >/dev/null 2>&1 && ok "Langfuse up on :3000" || miss "Langfuse not up — ./scripts/run_stack.sh"
curl -sf -m 2 http://localhost:8000/health >/dev/null 2>&1 && ok "Predictor API up on :8000" || miss "Predictor API not up — ./scripts/run_api.sh or run_stack.sh"

echo; c_blue "Summary"
echo "  Green = ready. Yellow [TODO] = optional/your action. Offline dry-run works even if everything is yellow."
echo "  See docs/STATUS.md for the full gap analysis and docs/NEXT_STEPS.md for the handoff plan."
