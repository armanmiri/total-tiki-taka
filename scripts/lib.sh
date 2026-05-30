#!/usr/bin/env bash
# Shared helpers for the run scripts. Sourced, not executed.
set -euo pipefail

# Repo root = parent of the scripts/ dir, regardless of where we're called from.
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

c_green() { printf "\033[32m%s\033[0m\n" "$*"; }
c_yellow() { printf "\033[33m%s\033[0m\n" "$*"; }
c_red() { printf "\033[31m%s\033[0m\n" "$*"; }
c_blue() { printf "\033[36m%s\033[0m\n" "$*"; }

have() { command -v "$1" >/dev/null 2>&1; }

# Activate the project venv if present; otherwise warn.
activate_venv() {
  if [ -d "$REPO_ROOT/.venv" ]; then
    # shellcheck disable=SC1091
    source "$REPO_ROOT/.venv/bin/activate"
  else
    c_yellow "No .venv found — run ./scripts/bootstrap.sh first."
  fi
}
