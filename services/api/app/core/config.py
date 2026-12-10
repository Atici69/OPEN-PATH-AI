"""Uygulama ayarları. Değerler ortam değişkeninden okunur."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-change-me"  # noqa: S105 — gizli değer değil, uyarı işareti


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["dev", "staging", "prod"] = "dev"
    database_url: str = "sqlite+aiosqlite:///./openpath.db"
    redis_url: str = "redis://localhost:6379/0"
    valhalla_base_url: str | None = None
    agent_model_base_url: str | None = None
    agent_model_api_key: SecretStr | None = None
    agent_model_name: str | None = None
    agent_model_timeout_seconds: float = Field(default=20.0, ge=2.0, le=60.0)
    secret_key: str = DEV_SECRET
    cors_origins: list[str] = ["http://localhost:3000"]
    api_prefix: str = "/v1"

    access_token_minutes: int = Field(default=15, ge=1, le=120)
    refresh_token_days: int = Field(default=30, ge=1, le=365)
    max_failed_logins: int = Field(default=5, ge=3, le=20)
    lockout_minutes: int = Field(default=15, ge=1, le=1440)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    def check_production_safety(self) -> None:
        """Staging/üretimde zayıf sır ve geniş CORS yapılandırmasını reddet."""
        if self.environment == "dev":
            return
        if self.secret_key == DEV_SECRET or len(self.secret_key) < 32:
            raise RuntimeError(
                "STAGING/PROD ortamında SECRET_KEY en az 32 karakterlik özel bir değer olmalı."
            )
        model_api_key = (
            self.agent_model_api_key.get_secret_value()
            if self.agent_model_api_key is not None
            else None
        )
        model_settings = (
            self.agent_model_base_url or None,
            model_api_key or None,
            self.agent_model_name or None,
        )
        if any(model_settings):
            if not all(model_settings):
                raise RuntimeError(
                    "Ajan modeli için AGENT_MODEL_BASE_URL, AGENT_MODEL_API_KEY ve "
                    "AGENT_MODEL_NAME birlikte yapılandırılmalı."
                )
            if self.agent_model_base_url and not self.agent_model_base_url.startswith("https://"):
                raise RuntimeError("Staging/üretimde ajan model uç noktası HTTPS olmalı.")
        if not self.cors_origins or "*" in self.cors_origins:
            raise RuntimeError(
                "STAGING/PROD ortamında CORS_ORIGINS açıkça izin verilen alan adlarını içermeli."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
