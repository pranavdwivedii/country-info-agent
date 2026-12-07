"""Environment-backed application settings."""
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    app_name: str = "Country Intelligence AI"
    app_env: str = "development"
    llm_provider: str = "openai"
    llm_api_key: str | None = None
    llm_model: str = "gpt-4o-mini"
    rest_countries_base_url: str = "https://api.restcountries.com/countries/v5"
    rest_countries_api_key: str | None = None
    api_timeout: float = 8.0
    retry_attempts: int = 3
    retry_backoff_seconds: float = 0.25
    cache_ttl_seconds: int = 300
    cache_max_entries: int = 128
    cors_origins: str = ""

    model_config = SettingsConfigDict(env_file=PROJECT_ROOT / ".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def llm_enabled(self) -> bool:
        return self.llm_provider.lower() == "openai" and bool(self.llm_api_key)


@lru_cache
def get_settings() -> Settings:
    return Settings()
