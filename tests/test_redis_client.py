import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError
from redis.exceptions import TimeoutError as RedisTimeoutError

from src.core import redis_client as redis_module
from src.core.configs import settings
from src.core.redis_client import RedisManager


@pytest.fixture
def manager():
    return RedisManager()


@pytest.fixture
def mock_logger(monkeypatch):
    log = MagicMock()
    monkeypatch.setattr(redis_module, "logger", log)
    return log


def test_redis_url_built_from_host_port_db(monkeypatch):
    monkeypatch.setattr(settings, "REDIS_HOST", "redis.internal")
    monkeypatch.setattr(settings, "REDIS_PORT", 6380)
    monkeypatch.setattr(settings, "REDIS_DB", 2)
    assert settings.REDIS_URL == "redis://redis.internal:6380/2"


def test_init_without_host_disables_redis(manager, mock_logger, monkeypatch):
    monkeypatch.setattr(settings, "REDIS_HOST", "")
    from_url = MagicMock()
    monkeypatch.setattr(redis_module.Redis, "from_url", from_url)

    asyncio.run(manager.init())

    from_url.assert_not_called()
    assert manager._client is None
    assert manager._available() is False


def test_init_with_host_creates_client_and_pings(manager, mock_logger, monkeypatch, fake_redis):
    monkeypatch.setattr(settings, "REDIS_HOST", "localhost")
    from_url = MagicMock(return_value=fake_redis)
    monkeypatch.setattr(redis_module.Redis, "from_url", from_url)

    asyncio.run(manager.init())

    assert manager._client is fake_redis
    kwargs = from_url.call_args.kwargs
    assert from_url.call_args.args[0] == settings.REDIS_URL
    assert kwargs["max_connections"] == settings.REDIS_MAX_CONNECTIONS
    assert kwargs["socket_timeout"] == settings.REDIS_SOCKET_TIMEOUT_SECONDS
    assert kwargs["decode_responses"] is False
    mock_logger.warning.assert_not_called()


def test_init_keeps_client_when_ping_fails(manager, mock_logger, monkeypatch):
    monkeypatch.setattr(settings, "REDIS_HOST", "localhost")
    client = MagicMock()
    client.ping = AsyncMock(side_effect=RedisConnectionError("refused"))
    monkeypatch.setattr(redis_module.Redis, "from_url", MagicMock(return_value=client))

    asyncio.run(manager.init())

    assert manager._client is client  # reconnects on its own later
    mock_logger.warning.assert_called_once()


def test_init_is_idempotent(manager, monkeypatch, fake_redis):
    manager._client = fake_redis
    from_url = MagicMock()
    monkeypatch.setattr(redis_module.Redis, "from_url", from_url)

    asyncio.run(manager.init())

    from_url.assert_not_called()


def test_get_and_set_return_none_when_disabled(manager):
    async def run():
        await manager.set("k", b"v", 60)
        return await manager.get("k")

    assert asyncio.run(run()) is None


def test_set_then_get_roundtrip(manager, fake_redis):
    manager._client = fake_redis

    async def run():
        await manager.set("k", b"v", 60)
        return await manager.get("k")

    assert asyncio.run(run()) == b"v"
    assert fake_redis.ttls["k"] == 60


def test_set_with_non_positive_ttl_is_skipped(manager, fake_redis):
    manager._client = fake_redis
    asyncio.run(manager.set("k", b"v", 0))
    assert fake_redis.store == {}


@pytest.mark.parametrize("error", [RedisTimeoutError("timeout"), OSError("network down")])
def test_get_error_returns_none_and_trips_breaker(manager, mock_logger, error):
    client = MagicMock()
    client.get = AsyncMock(side_effect=error)
    manager._client = client

    async def run():
        first = await manager.get("k")
        second = await manager.get("k")  # skipped: breaker is open
        return first, second

    assert asyncio.run(run()) == (None, None)
    assert client.get.await_count == 1
    assert manager._available() is False
    mock_logger.warning.assert_called_once()


def test_set_error_is_swallowed_and_trips_breaker(manager, mock_logger):
    client = MagicMock()
    client.set = AsyncMock(side_effect=RedisConnectionError("refused"))
    manager._client = client

    asyncio.run(manager.set("k", b"v", 60))

    assert manager._available() is False
    mock_logger.warning.assert_called_once()


def test_breaker_logs_once_per_window(manager, mock_logger):
    manager._trip("GET", "k1", RuntimeError("x"))
    manager._trip("GET", "k2", RuntimeError("x"))  # still inside the window
    mock_logger.warning.assert_called_once()


def test_breaker_closes_after_retry_window(manager, monkeypatch, fake_redis):
    now = [1000.0]
    monkeypatch.setattr(redis_module.time, "monotonic", lambda: now[0])
    manager._client = fake_redis

    manager._trip("GET", "k", RuntimeError("x"))
    assert manager._available() is False

    now[0] += settings.REDIS_RETRY_AFTER_SECONDS
    assert manager._available() is True


def test_set_in_background_writes_and_close_waits(manager, fake_redis):
    manager._client = fake_redis

    async def run():
        manager.set_in_background("k", b"v", 60)
        assert len(manager._background) == 1
        await manager.close()

    asyncio.run(run())
    assert fake_redis.store == {"k": b"v"}
    assert fake_redis.closed is True
    assert manager._client is None
    assert manager._background == set()


def test_set_in_background_skipped_when_disabled_or_no_ttl(manager, fake_redis):
    async def run():
        manager.set_in_background("k", b"v", 60)  # disabled
        manager._client = fake_redis
        manager.set_in_background("k", b"v", 0)  # no TTL

    asyncio.run(run())
    assert manager._background == set()
    assert fake_redis.store == {}


def test_close_without_client_is_safe(manager):
    asyncio.run(manager.close())
    assert manager._client is None
