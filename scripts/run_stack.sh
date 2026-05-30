#!/usr/bin/env bash
# Start the local stack: self-hosted Langfuse + datastores + predictor API.
# Ollama is expected to run on the HOST (ollama serve) so it uses the GPU.
source "$(dirname "${BASH_SOURCE[0]}")/lib.sh"

have docker || { c_red "docker not installed"; exit 1; }
[ -f infra/local/.env ] || { c_red "infra/local/.env missing — run ./scripts/bootstrap.sh"; exit 1; }

c_blue "==> docker compose up (Langfuse web/worker, Postgres, ClickHouse, Redis, MinIO, predictor-api)"
( cd infra/local && docker compose up -d )

c_blue "==> Waiting for Langfuse on http://localhost:3000 ..."
for _ in $(seq 1 60); do
  if curl -sf -m 2 http://localhost:3000 >/dev/null 2>&1; then c_green "    Langfuse is up."; break; fi
  sleep 2
done

c_green "==> Stack started."
echo "    Langfuse UI:   http://localhost:3000"
echo "    Predictor API: http://localhost:8000/health"
echo "    Stop with:     ./scripts/stop_stack.sh"
