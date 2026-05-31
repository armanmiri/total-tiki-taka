# Single image for all Python services (MCP server, predictor API, eval harness).
# The compose file / ECS task definition overrides the command per service.
FROM python:3.11-slim AS base

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# System deps for xgboost / lxml.
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies first for better layer caching.
COPY pyproject.toml README.md ./
# AWS extra pulls in boto3 for the Bedrock inference path.
RUN pip install --upgrade pip && pip install ".[aws]" || true

# Now copy source and install the package itself.
COPY shared ./shared
COPY football_mcp ./football_mcp
COPY match_predictor ./match_predictor
COPY llm_eval ./llm_eval
COPY dashboard ./dashboard
RUN pip install ".[aws]"

# Default: the prediction API. Override `command:` for other services.
EXPOSE 8000
CMD ["uvicorn", "match_predictor.api.app:app", "--host", "0.0.0.0", "--port", "8000"]
