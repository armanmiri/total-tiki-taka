.PHONY: help install dev test lint typecheck check mcp-list mcp-dry predict train eval-dry stack-up stack-down tf-init tf-plan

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

train:  ## Train the XGBoost model (synthetic data if none present)
	python -m match_predictor.src.train

eval-dry:  ## Run the eval pipeline against the mock model
	DRY_RUN=true python -m llm_eval.src.pipeline --models mock-a,mock-b --dry-run

stack-up:  ## Start the local Langfuse + API stack
	cd infra/local && cp -n .env.example .env || true && docker compose up -d

stack-down:  ## Stop the local stack
	cd infra/local && docker compose down

tf-init:  ## Terraform init (AWS stack)
	cd infra/aws && terraform init

tf-plan:  ## Terraform plan (AWS stack — review only, no apply)
	cd infra/aws && terraform plan
