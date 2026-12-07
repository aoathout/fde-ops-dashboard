from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from ops_dashboard.constants import (
    ALLOWED_LOG_LEVELS,
    CUSTOMER_DIR,
    DEFAULT_APP_ENV,
    DEFAULT_DAILY_SPEND_CAP_USD,
    DEFAULT_DATA_RAW_DIR,
    DEFAULT_HOST,
    DEFAULT_LLM_FIXTURE_DIR,
    DEFAULT_LLM_MODEL,
    DEFAULT_LOG_LEVEL,
    DEFAULT_PORT,
    DEFAULT_USER_AGENT,
    FIXTURE_PROVIDER,
    MART_DIR,
    SNAPSHOT_DIR,
)


class Settings(BaseSettings):
    """Runtime configuration from the environment and an optional .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    host: str = DEFAULT_HOST
    port: int = Field(default=DEFAULT_PORT, ge=1, le=65535)
    log_level: str = DEFAULT_LOG_LEVEL
    app_env: str = DEFAULT_APP_ENV
    http_user_agent: str = DEFAULT_USER_AGENT
    socrata_app_token: str = ""
    data_raw_dir: Path = Path(DEFAULT_DATA_RAW_DIR)
    snapshot_dir: Path = Path(SNAPSHOT_DIR)
    customer_dir: Path = Path(CUSTOMER_DIR)
    mart_dir: Path = Path(MART_DIR)
    llm_recorded_fixtures: bool = True
    llm_provider: str = FIXTURE_PROVIDER
    llm_model: str = DEFAULT_LLM_MODEL
    llm_fixture_dir: Path = Path(DEFAULT_LLM_FIXTURE_DIR)
    daily_spend_cap_usd: float = Field(
        default=DEFAULT_DAILY_SPEND_CAP_USD,
        ge=0,
    )

    @field_validator("log_level")
    @classmethod
    def normalize_log_level(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in ALLOWED_LOG_LEVELS:
            allowed = ", ".join(ALLOWED_LOG_LEVELS)
            raise ValueError(f"log_level must be one of: {allowed}")
        return normalized

    @field_validator("http_user_agent")
    @classmethod
    def require_user_agent(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("http_user_agent must identify this application")
        return stripped
