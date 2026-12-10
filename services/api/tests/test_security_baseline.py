"""Aşama 5 güvenlik tabanı regresyon testleri."""

import pytest
from fastapi.testclient import TestClient

from app.core.config import DEV_SECRET, Settings
from app.main import app


def test_staging_rejects_default_secret() -> None:
    settings = Settings(environment="staging", secret_key=DEV_SECRET)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        settings.check_production_safety()


def test_production_rejects_short_secret() -> None:
    settings = Settings(environment="prod", secret_key="too-short")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        settings.check_production_safety()


def test_production_rejects_wildcard_cors() -> None:
    settings = Settings(
        environment="prod",
        secret_key="s" * 48,
        cors_origins=["*"],
    )
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        settings.check_production_safety()


def test_production_accepts_explicit_secure_settings() -> None:
    settings = Settings(
        environment="prod",
        secret_key="s" * 48,
        cors_origins=["https://app.openpath.example"],
    )
    settings.check_production_safety()


def test_api_emits_security_headers(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
