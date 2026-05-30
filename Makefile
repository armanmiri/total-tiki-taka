.PHONY: help install dev test lint typecheck check mcp-list mcp-dry predict train ingest seed-demo eval-dry redteam-dry dashboard doctor integrations stack-up stack-down tf-init tf-plan

help:  ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

install:  ## Install the package
	pip install -e .

dev:  ## Install with dev + aws extras
	pip install -e ".[dev,aws]"

test:  ## Run the test suite (offline, dry-run)
	DRY_RUN=true pytest -q

lint:  ## Ruff lint
	ruff check .

typecheck:  ## mypy on the shared layer + packages
	mypy shared football_mcp match_predictor llm_eval || true

check: lint test  ## Lint + test (CI gate)

mcp-list:  ## List MCP tools
	python -m football_mcp.server --list

mcp-dry:  ## Run the MCP server with mocked data (stdio)
	python -m football_mcp.server --dry-run

predict:  ## Example prediction (dry-run)
	DRY_RUN=true python -c "from match_predictor.src.predict import predict; import json; print(json.dumps(predict('Arsenal','Chelsea',31), indent=2))"

train:  ## Train the XGBoost model (uses committed sample data if no real CSV)
	python -m match_predictor.src.train

ingest:  ## Download free public data (football-data.co.uk) -> matches.csv
	python -m match_predictor.src.ingest

seed-demo:  ## Seed sample data so the whole project + dashboard show data
	./scripts/seed_demo.sh

eval-dry:  ## Run the eval pipeline against the mock model
	DRY_RUN=true python -m llm_eval.src.pipeline --models mock-a,mock-b --dry-run

redteam-dry:  ## Run the security red-team suite against the mock model
	DRY_RUN=true python -m llm_eval.redteam.runner --model mock --dry-run

dashboard:  ## Launch the local observability dashboard (http://localhost:8050)
	uvicorn dashboard.app:app --host 127.0.0.1 --port 8050 --reload

doctor:  ## Print environment / readiness gap analysis
	./scripts/doctor.sh

integrations:  ## Show which optional OSS integrations are installed
	python -c "from llm_eval.integrations import summary; print(summary())"

stack-up:  ## Start the local Langfuse + API + dashboard stack
	cd infra/local && cp -n .env.example .env || true && docker compose up -d

stack-down:  ## Stop the local stack
	cd infra/local && docker compose down

tf-init:  ## Terraform init (AWS stack)
	cd infra/aws && terraform init

tf-plan:  ## Terraform plan (AWS stack — review only, no apply)
	cd infra/aws && terraform plan
