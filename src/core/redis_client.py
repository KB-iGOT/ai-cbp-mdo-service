"""
Async Redis client (redis.asyncio), shared by the whole process.

Redis is an optional cache layer: if REDIS_HOST is empty, or Redis is slow or
down, callers get None and fall through to the database. A Redis problem must
never fail a request.

Circuit breaker: after a Redis error, Redis is skipped for REDIS_RETRY_AFTER_SECONDS,
so an outage (or a hanging Redis) costs one timeout per window instead of one per
cache miss, and logs one warning per window instead of flooding the logs.
"""
import asyncio
import time
from typing import Optional

from redis.asyncio import Redis
from redis.exceptions import RedisError

from .configs import settings
from .logger import logger


class RedisManager:
    def __init__(self) -> None:
        self._client: Optional[Redis] = None
        self._down_until: float = 0.0
        self._background: set[asyncio.Task] = set()

    def _available(self) -> bool:
        return self._client is not None and time.monotonic() >= self._down_until

    def _trip(self, op: str, key: str, error: Exception) -> None:
        if time.monotonic() >= self._down_until:
            logger.warning(
                f"Redis {op} failed for {key}: {error}. "
                f"Skipping Redis for {settings.REDIS_RETRY_AFTER_SECONDS}s"
            )
        self._down_until = time.monotonic() + settings.REDIS_RETRY_AFTER_SECONDS

    async def init(self) -> None:
        if self._client is not None:
            return
        if not settings.REDIS_HOST:
            logger.info("ℹ️ REDIS_HOST not set, Redis cache layer disabled")
            return
        self._client = Redis.from_url(
            settings.REDIS_URL,
            max_connections=settings.REDIS_MAX_CONNECTIONS,
            socket_timeout=settings.REDIS_SOCKET_TIMEOUT_SECONDS,
            socket_connect_timeout=settings.REDIS_SOCKET_TIMEOUT_SECONDS,
            health_check_interval=30,
            decode_responses=False,
        )
        try:
            await self._client.ping()
            logger.info("✅ Redis connected")
        except (RedisError, OSError) as e:
            # Keep the client: it reconnects on its own once Redis is reachable.
            logger.warning(f"⚠️ Redis not reachable at startup, falling back to DB until it is: {e}")

    async def close(self) -> None:
        if self._background:
            await asyncio.gather(*self._background, return_exceptions=True)
        if self._client is not None:
            await self._client.aclose()
            self._client = None

    async def get(self, key: str) -> Optional[bytes]:
        """Return the stored bytes, or None on a miss, when disabled or skipped, or on any Redis error."""
        if not self._available():
            return None
        try:
            return await self._client.get(key)
        except (RedisError, OSError) as e:
            self._trip("GET", key, e)
            return None

    async def set(self, key: str, value: bytes, ttl_seconds: int) -> None:
        """Store value with a TTL. Errors are logged and ignored."""
        if ttl_seconds <= 0 or not self._available():
            return
        try:
            await self._client.set(key, value, ex=ttl_seconds)
        except (RedisError, OSError) as e:
            self._trip("SET", key, e)

    def set_in_background(self, key: str, value: bytes, ttl_seconds: int) -> None:
        """Fire-and-forget SET, so the response does not wait for the Redis write."""
        if ttl_seconds <= 0 or not self._available():
            return
        task = asyncio.ensure_future(self.set(key, value, ttl_seconds))
        self._background.add(task)  # keep a reference until it finishes
        task.add_done_callback(self._background.discard)


redis_manager = RedisManager()
