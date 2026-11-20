"""Central configuration for the whole monorepo.

One ``Settings`` object, loaded from environment / ``.env``. The single most
important switch is ``DEPLOY_ENV`` (``local`` | ``aws``) which selects the LLM
backend (Ollama vs Bedrock) without any code change in the calling projects.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Store validated application settings loaded from environment variables.

    Attributes:
        deploy_env: Selects local or AWS service defaults.
        llm_provider: Optional explicit model provider override.
        dry_run: Enables deterministic offline behavior.
    """

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # ----- deployment switch --------------------------------------------------
    deploy_env: Literal["local", "aws"] = Field(default="local", alias="DEPLOY_ENV")

    # ----- LLM provider override ---------------------------------------------
    # None -> infer from DEPLOY_ENV (local=ollama, aws=bedrock). Set explicitly
    # to "openai_compatible" to use a FREE cloud API (Groq/OpenRouter/Gemini)
    # and run NO local model.
    llm_provider: Literal["ollama", "bedrock", "openai_compatible", "mock"] | None = Field(
        default=None, alias="LLM_PROVIDER"
    )

    # ----- LLM: local (Ollama) ------------------------------------------------
    ollama_host: str = Field(default="http://localhost:11434", alias="OLLAMA_HOST")
    ollama_model: str = Field(default="llama3.1:8b", alias="OLLAMA_MODEL")

    # ----- LLM: openai-compatible cloud (Groq / OpenRouter / Gemini / Together)
    llm_base_url: str = Field(default="https://api.groq.com/openai/v1", alias="LLM_BASE_URL")
    llm_api_key: str | None = Field(default=None, alias="LLM_API_KEY")
    llm_model: str = Field(default="llama-3.1-8b-instant", alias="LLM_MODEL")

    # ----- LLM: aws (Bedrock) -------------------------------------------------
    aws_region: str = Field(default="us-west-2", alias="AWS_REGION")
    bedrock_model_id: str = Field(
        default="anthropic.claude-3-5-haiku-20241022-v1:0", alias="BEDROCK_MODEL_ID"
    )

    # ----- judge model (eval harness) ----------------------------------------
    # The judge is intentionally a separate knob: stronger model than the ones
    # under test. Locally this is a bigger Ollama model; on AWS it is Bedrock.
    judge_model: str = Field(default="qwen2.5:14b", alias="JUDGE_MODEL")

    # ----- Langfuse (deep eval / tracing) ------------------------------------
    langfuse_host: str = Field(default="http://localhost:3000", alias="LANGFUSE_HOST")
    langfuse_public_key: str | None = Field(default=None, alias="LANGFUSE_PUBLIC_KEY")
    langfuse_secret_key: str | None = Field(default=None, alias="LANGFUSE_SECRET_KEY")

    # ----- data source API keys (free tiers; optional in dry-run) ------------
    football_data_api_key: str | None = Field(default=None, alias="FOOTBALL_DATA_API_KEY")
    odds_api_key: str | None = Field(default=None, alias="ODDS_API_KEY")

    # ----- behaviour ----------------------------------------------------------
    dry_run: bool = Field(default=False, alias="DRY_RUN")
    cache_dir: Path = Field(default=REPO_ROOT / ".cache", alias="CACHE_DIR")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # ----- on-device log store (powers the observability UI) ------------------
    # Every event (LLM call, tool call, eval/redteam result) is also written as
    # JSONL here, so all observability data is captured locally even when
    # Langfuse is off. On AWS this is complemented by CloudWatch + Langfuse.
    log_sink_enabled: bool = Field(default=True, alias="LOG_SINK_ENABLED")
    log_dir: Path = Field(default=REPO_ROOT / "var" / "logs", alias="LOG_DIR")

    @property
    def langfuse_enabled(self) -> bool:
        """Report whether both Langfuse credentials are configured."""
        return bool(self.langfuse_public_key and self.langfuse_secret_key)

    @property
    def is_aws(self) -> bool:
        """Report whether the deployment targets AWS."""
        return self.deploy_env == "aws"


@lru_cache
def get_settings() -> Settings:
    """Return the cached settings object for this process.

    Returns:
        The validated application settings.
    """
    return Settings()


settings = get_settings()
