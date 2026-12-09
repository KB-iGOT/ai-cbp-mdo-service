import asyncio
import contextlib
from unittest.mock import AsyncMock, MagicMock

import pytest

from src import main as main_module


@pytest.fixture
def mocks(monkeypatch):
    conn = MagicMock()
    conn.run_sync = AsyncMock()

    @contextlib.asynccontextmanager
    async def connect():
        yield conn

    m = MagicMock()
    m.conn = conn
    m.db_init = MagicMock()
    m.db_close = AsyncMock()
    m.redis_init = AsyncMock()
    m.redis_close = AsyncMock()
    monkeypatch.setattr(main_module.sessionmanager, "init", m.db_init)
    monkeypatch.setattr(main_module.sessionmanager, "connect", connect)
    monkeypatch.setattr(main_module.sessionmanager, "close", m.db_close)
    monkeypatch.setattr(main_module.redis_manager, "init", m.redis_init)
    monkeypatch.setattr(main_module.redis_manager, "close", m.redis_close)
    return m


def test_learner_route_is_registered():
    paths = {getattr(r, "path", None) for r in main_module.app.routes}
    assert "/v1/learner/cbp-plan" in paths


def test_lifespan_starts_and_stops_db_and_redis(mocks):
    async def run():
        async with main_module.lifespan(main_module.app):
            mocks.redis_init.assert_awaited_once()
            mocks.redis_close.assert_not_awaited()

    asyncio.run(run())
    mocks.db_init.assert_called_once()
    mocks.conn.run_sync.assert_awaited_once()
    mocks.db_close.assert_awaited_once()
    mocks.redis_close.assert_awaited_once()


def test_lifespan_fails_when_db_init_fails(mocks):
    mocks.db_init.side_effect = RuntimeError("db unreachable")

    async def run():
        async with main_module.lifespan(main_module.app):
            pass

    with pytest.raises(RuntimeError):
        asyncio.run(run())
    mocks.redis_init.assert_not_awaited()
