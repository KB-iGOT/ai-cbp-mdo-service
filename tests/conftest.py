"""
Shared test setup.

Settings are read when `src` is first imported, so the environment is fixed here,
before any test module imports application code. Real environment variables take
precedence over .env, so tests never use a developer's local DB or Redis.
"""
import os

os.environ["DATABASE_URL"] = "postgresql+asyncpg://test:test@localhost:5432/test"
os.environ["REDIS_HOST"] = ""
os.environ["SUNBIRD_SSO_URL"] = "https://sso.test/auth/"

import pytest  # noqa: E402

# Register every ORM model, as the app does at startup, so relationships by name
# (e.g. "User") resolve whichever test file runs first.
import src.models.designation_approval  # noqa: E402,F401
import src.models.mdo_approval  # noqa: E402,F401
import src.models.user  # noqa: E402,F401

from src.controller.learner import learner_plan_cache  # noqa: E402
from src.core.redis_client import redis_manager  # noqa: E402


class FakeRedis:
    """In-memory stand-in for redis.asyncio.Redis (only the calls the app makes)."""

    def __init__(self):
        self.store: dict[str, bytes] = {}
        self.ttls: dict[str, int] = {}
        self.closed = False

    async def ping(self):
        return True

    async def get(self, key):
        return self.store.get(key)

    async def set(self, key, value, ex=None):
        self.store[key] = value
        self.ttls[key] = ex
        return True

    async def aclose(self):
        self.closed = True


@pytest.fixture
def fake_redis():
    return FakeRedis()


@pytest.fixture(autouse=True)
def reset_shared_state():
    """Module-level singletons must not leak state between tests."""
    learner_plan_cache.clear()
    redis_manager._client = None
    redis_manager._down_until = 0.0
    redis_manager._background = set()
    yield
    learner_plan_cache.clear()
    redis_manager._client = None
    redis_manager._down_until = 0.0
    redis_manager._background = set()
