"""FastAPI service exposing the match predictor.

    POST /predict {home_team, away_team, matchday?} -> prediction + briefing
    GET  /health

This is the same prediction path the MCP ``predict_match`` tool uses, so the
REST API and the MCP tool can never drift apart. Containerised for both the
local docker-compose stack and the AWS ECS Fargate deployment.
"""

from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel

from match_predictor.src.predict import predict
from shared.config import settings

app = FastAPI(title="match-predictor", version="0.1.0")


class PredictRequest(BaseModel):
    """Validate fields accepted by the prediction endpoint."""

    home_team: str
    away_team: str
    matchday: int | None = None
    fixture_id: int | None = None
    with_briefing: bool = True


@app.get("/health")
def health() -> dict:
    """Return service and runtime configuration health details."""
    return {
        "status": "ok",
        "deploy_env": settings.deploy_env,
        "langfuse": settings.langfuse_enabled,
    }


@app.post("/predict")
def predict_endpoint(req: PredictRequest) -> dict:
    """Generate a match prediction from a validated request.

    Args:
        req: Validated team names and optional match settings.

    Returns:
        A prediction payload with model features and an optional briefing.
    """
    return predict(
        home_team=req.home_team,
        away_team=req.away_team,
        matchday=req.matchday,
        fixture_id=req.fixture_id,
        with_briefing=req.with_briefing,
    )
