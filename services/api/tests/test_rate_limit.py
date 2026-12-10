"""Redis rate-limit middleware tests (development fallback)."""

from fastapi.testclient import TestClient


def test_login_endpoint_is_rate_limited(client: TestClient) -> None:
    for attempt in range(10):
        response = client.post(
            "/v1/auth/login",
            json={"email": f"unknown-{attempt}@example.com", "password": "WrongPassword123"},
        )
        assert response.status_code == 401

    limited = client.post(
        "/v1/auth/login",
        json={"email": "last@example.com", "password": "WrongPassword123"},
    )
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1
    assert limited.json()["detail"] == "Çok fazla istek. Lütfen daha sonra tekrar deneyin."


async def test_non_development_rate_limiter_fails_closed_without_redis() -> None:
    import pytest

    from app.core.rate_limit import RateLimitBackendUnavailable, RateLimiter

    limiter = RateLimiter(redis_client=None, environment="prod")
    with pytest.raises(RateLimitBackendUnavailable):
        await limiter.allow("test-key", limit=1, window_seconds=60)
