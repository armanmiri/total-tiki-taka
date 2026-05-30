#!/usr/bin/env bash
# One-time setup on your Mac: venv, deps, .env files, and stable Langfuse secrets.
# Safe to re-run; it won't overwrite existing .env files or secrets.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

c_blue "==> total-tiki-taka bootstrap (repo: $REPO_ROOT)"

# 1. Python venv -----------------------------------------------------------
PY=python3.11
have "$PY" || PY=python3
c_blue "==> Creating virtualenv with $PY"
[ -d .venv ] || "$PY" -m venv .venv
# shellcheck disable=SC1091
source .venv/bin/activate
python -m pip install --quiet --upgrade pip
c_blue "==> Installing package with dev + aws extras"
pip install --quiet -e ".[dev,aws]"
c_green "    deps installed"

# 2. App .env --------------------------------------------------------------
if [ ! -f .env ]; then
  cp .env.example .env
  c_green "    created .env from .env.example  (edit to add real API keys)"
else
  c_yellow "    .env already exists — left untouched"
fi

# 3. Local stack .env with STABLE Langfuse secrets -------------------------
if [ ! -f infra/local/.env ]; then
  cp infra/local/.env.example infra/local/.env
  SALT="$(openssl rand -base64 32)"
  ENCKEY="$(openssl rand -hex 32)"
  NEXTAUTH="$(openssl rand -base64 32)"
  # macOS sed needs the empty '' after -i
  sed -i '' "s|^LANGFUSE_SALT=.*|LANGFUSE_SALT=${SALT}|" infra/local/.env
  sed -i '' "s|^LANGFUSE_ENCRYPTION_KEY=.*|LANGFUSE_ENCRYPTION_KEY=${ENCKEY}|" infra/local/.env
  sed -i '' "s|^LANGFUSE_NEXTAUTH_SECRET=.*|LANGFUSE_NEXTAUTH_SECRET=${NEXTAUTH}|" infra/local/.env
  c_green "    created infra/local/.env with freshly generated stable secrets"
  c_yellow "    >>> BACK UP infra/local/.env — rotating these secrets makes Langfuse data unreadable."
else
  c_yellow "    infra/local/.env already exists — left untouched (secrets preserved)"
fi

c_blue "==> Bootstrap complete. Next:"
echo "    ./scripts/doctor.sh        # gap analysis: what's ready, what's missing"
echo "    ./scripts/run_tests.sh     # offline test suite (no keys needed)"
echo "    ./scripts/pull_models.sh   # pull Ollama models"
echo "    ./scripts/run_stack.sh     # start local Langfuse + API"
