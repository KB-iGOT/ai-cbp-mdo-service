import asyncio
import contextlib
import json
import zlib
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.controller import learner as controller_module
from src.controller.learner import (
    SOURCE_DB,
    SOURCE_LOCAL,
    SOURCE_REDIS,
    LearnerController,
    _clean_competencies,
    _flatten_courses,
    learner_plan_cache,
)
from src.core.configs import settings
from src.core.redis_client import redis_manager

PLAN = b'{"designation_name":"Office Assistant"}'
PREFIX = settings.LEARNER_REDIS_KEY_PREFIX


def plan_row(**overrides):
    row = dict(
        state_center_id="S1",
        state_center_name="SIKKIM",
        department_id="D1",
        department_name="Home Department",
        designation_name="Office Assistant",
        competencies=[
            {
                "type": "Behavioral",
                "theme": "Solution Orientation",
                "sub_theme": "Attention to Detail",
                "competency_id": "BEH-009",
                "delivery_mode": "Online",
                "proficiency_level": "Operational",
                "proficiency_rationale": "r1",
                "delivery_mode_rationale": "r2",
            }
        ],
        cbp_plan_data=[
            {
                "id": "rec-1",
                "selected_courses": [
                    {"identifier": "do_1", "course": "Course 1", "competencies": [{"competencyAreaName": "Functional"}]},
                    {"identifier": "do_2", "course": "Course 2"},
                ],
            }
        ],
    )
    row.update(overrides)
    return SimpleNamespace(**row)


@pytest.fixture
def controller():
    return LearnerController()


@pytest.fixture
def db_loader(controller, monkeypatch):
    loader = AsyncMock(return_value=PLAN)
    monkeypatch.setattr(controller, "_load_from_db", loader)
    return loader


async def drain_background():
    if redis_manager._background:
        await asyncio.gather(*redis_manager._background)


# ---------- helpers ----------

def test_clean_competencies_removes_internal_fields():
    result = _clean_competencies(plan_row().competencies)
    assert result == [{"type": "Behavioral", "theme": "Solution Orientation", "sub_theme": "Attention to Detail"}]


def test_clean_competencies_handles_empty_and_non_dict_items():
    assert _clean_competencies(None) == []
    assert _clean_competencies([]) == []
    assert _clean_competencies(["plain", {"type": "Domain", "competency_id": "X"}]) == ["plain", {"type": "Domain"}]


def test_flatten_courses_maps_and_deduplicates():
    data = [
        {"selected_courses": [
            {"identifier": "do_1", "course": "Course 1", "competencies": [{"a": 1}], "rationale": "hidden"},
            {"identifier": "do_2", "course": "Course 2", "competencies": None},
        ]},
        {"selected_courses": [{"identifier": "do_1", "course": "Duplicate"}]},
    ]
    courses = _flatten_courses(data)
    assert [c.model_dump() for c in courses] == [
        {"identifier": "do_1", "name": "Course 1", "competencies": [{"a": 1}]},
        {"identifier": "do_2", "name": "Course 2", "competencies": []},
    ]


def test_flatten_courses_accepts_single_record_dict():
    courses = _flatten_courses({"selected_courses": [{"identifier": "do_1", "course": "Course 1"}]})
    assert [c.identifier for c in courses] == ["do_1"]


@pytest.mark.parametrize("data", [None, [], {}, ["not-a-dict"], [{"selected_courses": None}]])
def test_flatten_courses_empty_or_invalid_input(data):
    assert _flatten_courses(data) == []


def test_flatten_courses_skips_courses_without_identifier():
    data = [{"selected_courses": [{"course": "No id"}, "not-a-dict", {"identifier": "", "course": "Empty id"}]}]
    assert _flatten_courses(data) == []


# ---------- get_published_plan: cache layers ----------

def test_db_load_caches_locally_and_writes_compressed_value_to_redis(controller, db_loader, fake_redis):
    redis_manager._client = fake_redis

    async def run():
        first = await controller.get_published_plan("S1", "D1", "Office Assistant")
        await drain_background()
        second = await controller.get_published_plan("S1", "D1", "Office Assistant")
        return first, second

    first, second = asyncio.run(run())
    assert first == (PLAN, SOURCE_DB)
    assert second == (PLAN, SOURCE_LOCAL)
    db_loader.assert_awaited_once_with("S1", "D1", "Office Assistant")

    key = f"{PREFIX}:S1:D1:office assistant"
    assert zlib.decompress(fake_redis.store[key]) == PLAN
    assert fake_redis.ttls[key] == settings.LEARNER_REDIS_TTL_SECONDS


def test_not_found_is_cached_in_both_layers(controller, db_loader, fake_redis):
    db_loader.return_value = None
    redis_manager._client = fake_redis

    async def run():
        first = await controller.get_published_plan("S1", None, "Clerk")
        await drain_background()
        second = await controller.get_published_plan("S1", None, "Clerk")
        return first, second

    assert asyncio.run(run()) == ((None, SOURCE_DB), (None, SOURCE_LOCAL))
    assert fake_redis.store[f"{PREFIX}:S1:_:clerk"] == b""
    db_loader.assert_awaited_once()


def test_redis_hit_skips_db(controller, db_loader, fake_redis):
    redis_manager._client = fake_redis
    fake_redis.store[f"{PREFIX}:S1:D1:office assistant"] = zlib.compress(PLAN)

    result = asyncio.run(controller.get_published_plan("S1", "D1", "Office Assistant"))

    assert result == (PLAN, SOURCE_REDIS)
    db_loader.assert_not_awaited()
    assert learner_plan_cache.peek(("S1", "D1", "office assistant")) == (True, (SOURCE_REDIS, PLAN))


def test_redis_not_found_marker_returns_none_without_db(controller, db_loader, fake_redis):
    redis_manager._client = fake_redis
    fake_redis.store[f"{PREFIX}:S1:_:clerk"] = b""

    assert asyncio.run(controller.get_published_plan("S1", None, "Clerk")) == (None, SOURCE_REDIS)
    db_loader.assert_not_awaited()


def test_corrupt_redis_value_falls_back_to_db_and_is_overwritten(controller, db_loader, fake_redis, monkeypatch):
    log = MagicMock()
    monkeypatch.setattr(controller_module, "logger", log)
    redis_manager._client = fake_redis
    key = f"{PREFIX}:S1:D1:office assistant"
    fake_redis.store[key] = b"not-zlib-data"

    async def run():
        result = await controller.get_published_plan("S1", "D1", "Office Assistant")
        await drain_background()
        return result

    assert asyncio.run(run()) == (PLAN, SOURCE_DB)
    log.warning.assert_called_once()
    assert zlib.decompress(fake_redis.store[key]) == PLAN


def test_redis_disabled_goes_straight_to_db(controller, db_loader):
    assert asyncio.run(controller.get_published_plan("S1", "D1", "Office Assistant")) == (PLAN, SOURCE_DB)
    assert redis_manager._background == set()


def test_redis_error_falls_back_to_db(controller, db_loader, monkeypatch):
    monkeypatch.setattr("src.core.redis_client.logger", MagicMock())
    client = MagicMock()
    client.get = AsyncMock(side_effect=OSError("redis down"))
    redis_manager._client = client

    assert asyncio.run(controller.get_published_plan("S1", "D1", "Office Assistant")) == (PLAN, SOURCE_DB)


def test_db_error_propagates_and_is_not_cached(controller, db_loader):
    db_loader.side_effect = RuntimeError("db down")

    with pytest.raises(RuntimeError):
        asyncio.run(controller.get_published_plan("S1", "D1", "Office Assistant"))
    assert len(learner_plan_cache) == 0


# ---------- get_published_plan: input normalization ----------

@pytest.mark.parametrize("designation", ["office assistant", "  OFFICE   Assistant ", "Office Assistant", "Office\tAssistant"])
def test_designation_variants_share_one_cache_entry(controller, db_loader, designation):
    async def run():
        await controller.get_published_plan("S1", "D1", "Office Assistant")
        return await controller.get_published_plan("S1", "D1", designation)

    assert asyncio.run(run()) == (PLAN, SOURCE_LOCAL)
    db_loader.assert_awaited_once()


@pytest.mark.parametrize("department_id", [None, "", "   "])
def test_empty_department_means_no_department(controller, db_loader, department_id):
    asyncio.run(controller.get_published_plan(" S1 ", department_id, "Clerk"))
    db_loader.assert_awaited_once_with("S1", None, "Clerk")


def test_department_level_and_state_level_plans_are_cached_separately(controller, db_loader):
    async def run():
        await controller.get_published_plan("S1", "D1", "Clerk")
        await controller.get_published_plan("S1", None, "Clerk")

    asyncio.run(run())
    assert db_loader.await_count == 2


def test_concurrent_misses_load_once(controller, db_loader):
    async def slow(*args):
        await asyncio.sleep(0.01)
        return PLAN

    db_loader.side_effect = slow

    async def run():
        return await asyncio.gather(*(controller.get_published_plan("S1", "D1", "Clerk") for _ in range(20)))

    results = asyncio.run(run())
    assert all(body == PLAN for body, _ in results)
    db_loader.assert_awaited_once()


# ---------- _load_from_db ----------

@pytest.fixture
def fake_session(monkeypatch):
    session = object()

    @contextlib.asynccontextmanager
    async def session_cm():
        yield session

    monkeypatch.setattr(controller_module.sessionmanager, "session", session_cm)
    return session


def test_load_from_db_builds_learner_response(controller, fake_session, monkeypatch):
    query = AsyncMock(return_value=plan_row())
    monkeypatch.setattr(controller_module.crud_learner, "get_latest_published_plan", query)

    body = asyncio.run(controller._load_from_db("S1", "D1", "Office Assistant"))

    query.assert_awaited_once_with(
        db=fake_session, state_center_id="S1", department_id="D1", designation="Office Assistant"
    )
    assert json.loads(body) == {
        "state_center_id": "S1",
        "state_center_name": "SIKKIM",
        "department_id": "D1",
        "department_name": "Home Department",
        "designation_name": "Office Assistant",
        "competencies": [
            {"type": "Behavioral", "theme": "Solution Orientation", "sub_theme": "Attention to Detail"}
        ],
        "cbp_plan_data": [
            {"identifier": "do_1", "name": "Course 1", "competencies": [{"competencyAreaName": "Functional"}]},
            {"identifier": "do_2", "name": "Course 2", "competencies": []},
        ],
    }


def test_load_from_db_state_level_plan_with_empty_data(controller, fake_session, monkeypatch):
    row = plan_row(department_id=None, department_name=None, competencies=None, cbp_plan_data=None)
    monkeypatch.setattr(controller_module.crud_learner, "get_latest_published_plan", AsyncMock(return_value=row))

    body = json.loads(asyncio.run(controller._load_from_db("S1", None, "Office Assistant")))

    assert body["department_id"] is None
    assert body["department_name"] is None
    assert body["competencies"] == []
    assert body["cbp_plan_data"] == []


def test_load_from_db_returns_none_when_no_row(controller, fake_session, monkeypatch):
    monkeypatch.setattr(controller_module.crud_learner, "get_latest_published_plan", AsyncMock(return_value=None))
    assert asyncio.run(controller._load_from_db("S1", "D1", "Clerk")) is None
