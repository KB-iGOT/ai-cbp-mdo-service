"""
In-process TTL cache with single-flight loading.

Built for hot read paths (e.g. learner APIs):
  * O(1) get/set backed by an OrderedDict (LRU eviction once max_entries is hit).
  * One TTL for every entry (found and "not found" alike).
  * Single-flight: when many concurrent requests miss the same key, only one
    coroutine runs the loader; the others await its result. This prevents a
    thundering herd on the database when a hot key expires.

The cache is per-process (per uvicorn worker / pod). Freshness across pods is
bounded by the TTL.
"""
import asyncio
import time
from collections import OrderedDict
from typing import Any, Awaitable, Callable, Hashable, Optional, Tuple


class AsyncTTLCache:
    def __init__(
        self,
        max_entries: int,
        ttl_seconds: float,
    ):
        self._max_entries = max_entries
        self._ttl = ttl_seconds
        self._data: "OrderedDict[Hashable, Tuple[float, Any]]" = OrderedDict()
        self._inflight: dict[Hashable, asyncio.Task] = {}

    def _get(self, key: Hashable) -> Tuple[bool, Any]:
        entry = self._data.get(key)
        if entry is None:
            return False, None
        expires_at, value = entry
        if expires_at < time.monotonic():
            self._data.pop(key, None)
            return False, None
        self._data.move_to_end(key)
        return True, value

    def _set(self, key: Hashable, value: Any) -> None:
        if self._ttl <= 0:
            return
        self._data[key] = (time.monotonic() + self._ttl, value)
        self._data.move_to_end(key)
        while len(self._data) > self._max_entries:
            self._data.popitem(last=False)

    def peek(self, key: Hashable) -> Tuple[bool, Any]:
        """Synchronous lookup: (True, value) on a fresh hit, (False, None) otherwise.
        Lets the hot path skip building the loader and awaiting a coroutine."""
        return self._get(key)

    async def get_or_load(
        self, key: Hashable, loader: Callable[[], Awaitable[Optional[Any]]]
    ) -> Optional[Any]:
        """Return the cached value for key, calling loader at most once per miss."""
        hit, value = self._get(key)
        if hit:
            return value

        task = self._inflight.get(key)
        if task is None:
            # The load runs in its own task, so cancelling the request that started it
            # (e.g. a client disconnect) does not cancel it for the other waiters.
            task = asyncio.ensure_future(self._load(key, loader))
            # Mark the error as retrieved, so asyncio does not log it if every waiter left.
            task.add_done_callback(lambda t: t.cancelled() or t.exception())
            self._inflight[key] = task
        # shield: a cancelled waiter stops waiting, but the shared load keeps running.
        return await asyncio.shield(task)

    async def _load(self, key: Hashable, loader: Callable[[], Awaitable[Optional[Any]]]) -> Optional[Any]:
        try:
            value = await loader()
            # Errors propagate to every waiter and are not cached: the next request retries.
            self._set(key, value)
            return value
        finally:
            self._inflight.pop(key, None)

    def clear(self) -> None:
        self._data.clear()

    def __len__(self) -> int:
        return len(self._data)
