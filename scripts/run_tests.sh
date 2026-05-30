#!/usr/bin/env bash
# Offline test suite — mock data + mock LLM, no keys or network required.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
activate_venv

c_blue "==> Linting (ruff)"
ruff check . || c_yellow "ruff reported issues (non-fatal for tests)"

c_blue "==> Running tests (DRY_RUN=true)"
DRY_RUN=true pytest -q "$@"
c_green "==> Tests complete"
