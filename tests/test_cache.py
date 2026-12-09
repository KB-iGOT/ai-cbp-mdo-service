import asyncio

import pytest

from src.core import cache as cache_module
from src.core.cache import AsyncTTLCache


class Clock:
    """Controllable replacement for time.monotonic."""

    def __init__(self, now: float = 1000.0):
        self.now = now

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def clock(monkeypatch):
    c = Clock()
    monkeypatch.setattr(cache_module.time, "monotonic", c)
    return c


def counting_loader(value, calls):
    async def loader():
        calls.append(1)
        return value
    return loader


def test_peek_miss_on_empty_cache():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    assert cache.peek("k") == (False, None)
    assert len(cache) == 0


def test_get_or_load_caches_value_and_peek_hits():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    calls = []

    async def run():
        first = await cache.get_or_load("k", counting_loader("v", calls))
        second = await cache.get_or_load("k", counting_loader("other", calls))
        return first, second

    assert asyncio.run(run()) == ("v", "v")
    assert len(calls) == 1
    assert cache.peek("k") == (True, "v")
    assert len(cache) == 1


def test_none_value_is_cached():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    calls = []

    async def run():
        await cache.get_or_load("k", counting_loader(None, calls))
        return await cache.get_or_load("k", counting_loader("v", calls))

    assert asyncio.run(run()) is None
    assert len(calls) == 1
    assert cache.peek("k") == (True, None)


def test_entry_expires_after_ttl(clock):
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    calls = []
    asyncio.run(cache.get_or_load("k", counting_loader("v1", calls)))

    clock.now += 59
    assert cache.peek("k") == (True, "v1")

    clock.now += 2
    assert cache.peek("k") == (False, None)
    assert len(cache) == 0  # expired entry removed

    assert asyncio.run(cache.get_or_load("k", counting_loader("v2", calls))) == "v2"
    assert len(calls) == 2


def test_zero_ttl_disables_caching():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=0)
    calls = []

    async def run():
        await cache.get_or_load("k", counting_loader("v", calls))
        await cache.get_or_load("k", counting_loader("v", calls))

    asyncio.run(run())
    assert len(calls) == 2
    assert len(cache) == 0


def test_lru_eviction_removes_least_recently_used():
    cache = AsyncTTLCache(max_entries=2, ttl_seconds=60)
    calls = []

    async def run():
        await cache.get_or_load("a", counting_loader("A", calls))
        await cache.get_or_load("b", counting_loader("B", calls))
        cache.peek("a")  # "a" is now the most recently used
        await cache.get_or_load("c", counting_loader("C", calls))

    asyncio.run(run())
    assert len(cache) == 2
    assert cache.peek("a") == (True, "A")
    assert cache.peek("b") == (False, None)  # evicted
    assert cache.peek("c") == (True, "C")


def test_single_flight_runs_loader_once_for_concurrent_misses():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    calls = []

    async def slow_loader():
        calls.append(1)
        await asyncio.sleep(0.01)
        return "v"

    async def run():
        return await asyncio.gather(*(cache.get_or_load("k", slow_loader) for _ in range(50)))

    results = asyncio.run(run())
    assert results == ["v"] * 50
    assert len(calls) == 1
    assert cache._inflight == {}


def test_different_keys_load_independently():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    calls = []

    async def run():
        return await asyncio.gather(
            cache.get_or_load("a", counting_loader("A", calls)),
            cache.get_or_load("b", counting_loader("B", calls)),
        )

    assert asyncio.run(run()) == ["A", "B"]
    assert len(calls) == 2


def test_loader_error_reaches_all_waiters_and_is_not_cached():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    calls = []

    async def failing_loader():
        calls.append(1)
        await asyncio.sleep(0.01)
        raise RuntimeError("db down")

    async def run():
        results = await asyncio.gather(
            cache.get_or_load("k", failing_loader),
            cache.get_or_load("k", failing_loader),
            return_exceptions=True,
        )
        # The failure is not cached: the next call runs the loader again.
        retry = await cache.get_or_load("k", counting_loader("v", calls))
        return results, retry

    results, retry = asyncio.run(run())
    assert all(isinstance(r, RuntimeError) for r in results)
    assert retry == "v"
    assert len(calls) == 2
    assert cache._inflight == {}


def test_cancelled_waiter_does_not_cancel_shared_load():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    calls = []

    async def slow_loader():
        calls.append(1)
        await asyncio.sleep(0.02)
        return "v"

    async def run():
        first = asyncio.ensure_future(cache.get_or_load("k", slow_loader))
        second = asyncio.ensure_future(cache.get_or_load("k", slow_loader))
        await asyncio.sleep(0)  # let both start waiting
        first.cancel()  # e.g. the client disconnected
        with pytest.raises(asyncio.CancelledError):
            await first
        return await second

    assert asyncio.run(run()) == "v"
    assert len(calls) == 1
    assert cache.peek("k") == (True, "v")


def test_load_survives_when_every_waiter_cancels():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)

    async def slow_loader():
        await asyncio.sleep(0.01)
        return "v"

    async def run():
        waiter = asyncio.ensure_future(cache.get_or_load("k", slow_loader))
        await asyncio.sleep(0)
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        await asyncio.sleep(0.03)  # the shared load finishes on its own

    asyncio.run(run())
    assert cache.peek("k") == (True, "v")


def test_failed_load_with_no_waiters_does_not_raise_unretrieved_error():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)

    async def failing_loader():
        await asyncio.sleep(0.01)
        raise RuntimeError("db down")

    async def run():
        waiter = asyncio.ensure_future(cache.get_or_load("k", failing_loader))
        await asyncio.sleep(0)
        waiter.cancel()
        with pytest.raises(asyncio.CancelledError):
            await waiter
        await asyncio.sleep(0.03)

    asyncio.run(run())
    assert cache.peek("k") == (False, None)
    assert cache._inflight == {}


def test_clear_removes_all_entries():
    cache = AsyncTTLCache(max_entries=10, ttl_seconds=60)
    asyncio.run(cache.get_or_load("k", counting_loader("v", [])))
    cache.clear()
    assert len(cache) == 0
    assert cache.peek("k") == (False, None)
