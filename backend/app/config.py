from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    app_name: str = "PatchPilot"
    app_env: str = "development"
    debug: bool = True
    api_prefix: str = "/api/v1"

    github_token: SecretStr | None = None
    llm_api_key: SecretStr | None = None
    llm_model: str = "openai/gpt-oss-120b"

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()