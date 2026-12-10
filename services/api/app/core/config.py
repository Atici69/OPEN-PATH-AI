"""Uygulama ayarları. Değerler ortam değişkeninden okunur."""

from functools import lru_cache
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-change-me"  # noqa: S105 — gizli değer değil, uyarı işareti


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: Literal["dev", "staging", "prod"] = "dev"
    database_url: str = "sqlite+aiosqlite:///./openpath.db"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = DEV_SECRET
    cors_origins: list[str] = ["http://localhost:3000"]
    api_prefix: str = "/v1"

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value

    def check_production_safety(self) -> None:
        """Üretimde varsayılan sır ile çalışmayı reddet."""
        if self.environment == "prod" and self.secret_key == DEV_SECRET:
            raise RuntimeError(
                "SECRET_KEY üretimde varsayılan değerde olamaz. Ortam değişkenini ayarlayın."
            )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
