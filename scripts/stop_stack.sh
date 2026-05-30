#!/usr/bin/env bash
# Stop the local docker-compose stack (data volumes are preserved).
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"
c_blue "==> docker compose down"
( cd infra/local && docker compose down )
c_green "==> Stack stopped (volumes kept; use 'docker compose down -v' to wipe data)."
