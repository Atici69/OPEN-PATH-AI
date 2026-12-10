"""Redis-backed atomic fixed-window rate limiting with a dev-only fallback."""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict
from typing import Any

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
        self._memory: dict[str, list[float]] = defaultdict(list)

    @staticmethod
    def client_key(client_host: str, policy: str, bucket: int) -> str:
        digest = hashlib.sha256(client_host.encode("utf-8")).hexdigest()[:24]
        return f"openpath:ratelimit:{policy}:{digest}:{bucket}"

    async def allow(self, key: str, limit: int, window_seconds: int) -> tuple[bool, int]:
        try:
            if self.redis is None:
                raise ConnectionError("Redis client is not configured.")
            count = int(await self.redis.eval(_INCREMENT_SCRIPT, 1, key, window_seconds))
        except Exception as error:
            if self.environment != "dev":
                raise RateLimitBackendUnavailable from error
            now = time.monotonic()
            bucket = self._memory[key]
            cutoff = now - window_seconds
            bucket[:] = [timestamp for timestamp in bucket if timestamp > cutoff]
            if len(bucket) >= limit:
                retry_after = max(1, int(window_seconds - (now - bucket[0])))
                return False, retry_after
            bucket.append(now)
            return True, 0

        if count <= limit:
            return True, 0
        ttl = int(await self.redis.ttl(key))
        return False, max(1, ttl)

    def clear_memory(self) -> None:
        """Clear only the development fallback; used by isolated tests."""
        self._memory.clear()

    async def close(self) -> None:
        if self.redis is not None:
            await self.redis.aclose()
