"""Configuration for the local agent engine."""

from __future__ import annotations

from pydantic_settings import BaseSettings


class AgentConfig(BaseSettings):
    """Runtime configuration loaded from env vars or .env file."""

    model_config = {"env_prefix": "MENTOROS_"}

    # Model backend selection: "auto" picks gemini if GCP project is set
    # without an Anthropic key, else claude. Explicit "claude" or "gemini"
    # forces one.
    model_backend: str = "auto"

    # Anthropic
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    # Gemini (Vertex AI, uses gcloud ADC)
    gcp_project: str = ""
    gcp_location: str = "us-central1"
    gemini_model: str = "gemini-2.5-flash"

    # Classification thresholds
    high_confidence_threshold: float = 0.85
    low_confidence_threshold: float = 0.40

    # Pre-filter
    prefilter_enabled: bool = True

    # API retry
    max_retries: int = 3
    retry_base_delay: float = 1.0  # seconds, doubled each retry

    # Agent loop
    poll_interval_seconds: float = 5.0

    # Demo / testing
    mock_mode: bool = False


def get_config() -> AgentConfig:
    """Return a singleton-ish config instance."""
    return AgentConfig()
