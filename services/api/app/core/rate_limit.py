"""Redis-backed atomic fixed-window rate limiting with a dev-only fallback."""

# ruff: noqa: I001

from __future__ import annotations

from collections.abc import Awaitable
from hashlib import sha256
from time import monotonic, time
from typing import Any, cast

from redis.asyncio import Redis


_INCREMENT_SCRIPT = """
local current = redis.call('INCR', KEYS[1])
if current == 1 then
    redis.call('EXPIRE', KEYS[1], ARGV[1])
end
return current
"""


class RateLimitBackendUnavailable(RuntimeError):
    """Raised when a production rate-limit store cannot be reached."""


class RateLimiter:
    """Redis is authoritative in staging/production; memory is dev/test fallback only."""

    def __init__(self, redis_client: Redis | None, environment: str) -> None:
        self.redis = redis_client
        self.environment = environment
        self._memory: dict[str, tuple[int, float]] = {}

    @staticmethod
    def client_key(client_host: str, policy: str, bucket: int) -> str:
        digest = sha256(client_host.encode("utf-8")).hexdigest()[:24]
        return f"openpath:ratelimit:{policy}:{digest}:{bucket}"

    async def allow(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        try:
            if self.redis is None:
                raise ConnectionError("Redis client is not configured.")
            count = int(
                await cast(
                    Awaitable[Any], self.redis.eval(_INCREMENT_SCRIPT, 1, key, str(window_seconds))
                )
            )
        except Exception as error:
            if self.environment != "dev":
                raise RateLimitBackendUnavailable from error
            now = monotonic()
            count, expires_at = self._memory.get(key, (0, 0.0))
            if now >= expires_at:
                count, expires_at = 0, now + window_seconds
            count += 1
            self._memory[key] = (count, expires_at)
            if len(self._memory) > 10_000:
                self._memory = {
                    item_key: item
                    for item_key, item in self._memory.items()
                    if item[1] > now
                }
            if count > limit:
                return False, max(1, int(expires_at - now))
            return True, 0

        if count <= limit:
            return True, 0
        retry_after = window_seconds - (int(time()) % window_seconds)
        return False, max(1, retry_after)

    def clear_memory(self) -> None:
        """Clear only the development fallback; used by isolated tests."""
        self._memory.clear()

    async def close(self) -> None:
        if self.redis is not None:
            await self.redis.aclose()
