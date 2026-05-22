from functools import cached_property

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "DEVBUILDER API"
    app_env: str = "local"
    api_v1_prefix: str = "/api/v1"
    backend_cors_origins: str = "http://localhost:3000,http://localhost:5173"

    database_url: str = "postgresql+asyncpg://devbuilder:devbuilder@localhost:5432/devbuilder"
    redis_url: str = "redis://localhost:6379/0"

    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com"
    openai_model: str = "gpt-4o-mini"

    ai_request_timeout_seconds: int = Field(default=30, ge=1)
    ai_max_retries: int = Field(default=2, ge=0)
    ai_daily_token_budget: int = Field(default=100_000, ge=1)
    ai_mock_mode: bool = False
    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = Field(default=120, ge=5)
    jwt_refresh_expire_days: int = Field(default=15, ge=1)
    jwt_refresh_cookie_name: str = "devbuilder_refresh_token"

    sandbox_image: str = "python:3.12-slim"
    sandbox_workdir: str = "/sandbox/workdir"
    sandbox_host_workdir: str = ""
    sandbox_timeout_seconds: int = Field(default=10, ge=1)
    sandbox_memory_limit: str = "256m"
    sandbox_cpu_limit: str = "0.5"

    @cached_property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",") if origin.strip()]


settings = Settings()
