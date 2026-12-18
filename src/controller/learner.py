"""
Controller for learner-facing endpoints.

Lookup order: L1 local in-process cache -> L2 Redis -> PostgreSQL.

  * L1 hit: return pre-serialized JSON bytes (no network, no DB, no Pydantic work).
  * L1 miss: one coroutine per key (single-flight) checks Redis; on a Redis miss it
    runs one indexed SELECT, serializes the result once, writes it to Redis, and
    the bytes are stored in L1.
  * Redis values are zlib-compressed (~5x smaller); L1 keeps the raw bytes, so
    the hot path never decompresses.
  * "Not found" is cached in both layers (empty value in Redis) with the same TTL.
  * Redis errors never fail a request: they fall through to the DB.
"""
import zlib
from typing import Optional, Tuple

from ..core.cache import AsyncTTLCache
from ..core.configs import settings
from ..core.database import sessionmanager
from ..core.logger import logger
from ..core.redis_client import redis_manager
from ..crud.learner import crud_learner, current_plan_year, normalize_designation
from ..schemas.learner import (
    LearnerCbpPlanResponse,
    LearnerCbpPlanResult,
    LearnerCompetency,
    LearnerCourse,
)


# Stored in Redis (uncompressed) for "no published plan", so the 404 is cached too.
_NOT_FOUND = b""
# Level 1: ~20% of original size at ~25 µs; higher levels gain little for much more CPU.
_ZLIB_LEVEL = 1

# Where a response came from, for logging.
SOURCE_LOCAL = "LOCAL"
SOURCE_REDIS = "REDIS"
SOURCE_DB = "DB"

# L1 stores (source, body); body None means "no published plan". Same TTL for both.
learner_plan_cache = AsyncTTLCache(
    max_entries=settings.LEARNER_CACHE_MAX_ENTRIES,
    ttl_seconds=settings.LEARNER_CACHE_TTL_SECONDS,
)


def _ref_id(value) -> Optional[str]:
    """A reference ID with surrounding whitespace removed; None if missing or blank."""
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def _competency_key(competency) -> Optional[Tuple[Optional[str], Optional[str], Optional[str]]]:
    """
    (area, theme, sub-theme) reference IDs of a course competency, trimmed so the same
    competency always merges into one entry; None if it has no reference IDs.
    """
    if not isinstance(competency, dict):
        return None
    key = (
        _ref_id(competency.get("competencyAreaRefId")),
        _ref_id(competency.get("competencyThemeRefId")),
        _ref_id(competency.get("competencySubThemeRefId")),
    )
    return key if any(key) else None


def _group_by_competency(cbp_plan_data) -> list[LearnerCompetency]:
    """
    Turn cbp_plan_data[].selected_courses[].competencies[] into one entry per competency
    (area, theme, sub-theme), each listing the plan's courses that cover it.

    Competencies keep the order they first appear in; a course is listed once per
    competency. Courses without an identifier or without competencies are left out.
    """
    if not cbp_plan_data:
        return []
    records = cbp_plan_data if isinstance(cbp_plan_data, list) else [cbp_plan_data]
    groups: dict = {}  # key -> (LearnerCompetency, set of course identifiers already added)
    for record in records:
        if not isinstance(record, dict):
            continue
        for course in record.get("selected_courses") or []:
            identifier = course.get("identifier") if isinstance(course, dict) else None
            if not identifier:
                continue
            for competency in course.get("competencies") or []:
                key = _competency_key(competency)
                if key is None:
                    continue
                if key not in groups:
                    area, theme, sub_theme = key
                    groups[key] = (
                        LearnerCompetency(
                            competencyAreaRefId=area,
                            competencyThemeRefId=theme,
                            competencySubThemeRefId=sub_theme,
                        ),
                        set(),
                    )
                entry, seen = groups[key]
                if identifier not in seen:
                    seen.add(identifier)
                    entry.courses.append(LearnerCourse(identifier=identifier, name=course.get("course")))
    return [entry for entry, _ in groups.values()]


class LearnerController:

    async def get_published_plan(
        self,
        state_center_id: str,
        department_id: Optional[str],
        designation: str,
    ) -> Tuple[Optional[bytes], str]:
        """
        Return (body, source): the plan as JSON bytes, or None when there is no plan
        published for the current financial year, and where it came from: LOCAL
        (in-process cache), REDIS or DB.
        """
        state_center_id = state_center_id.strip()
        department_id = (department_id or "").strip() or None
        designation_norm = normalize_designation(designation)
        key = (state_center_id, department_id, designation_norm)

        # L1 fast path: a synchronous dict lookup, no coroutine or closure is created.
        hit, entry = learner_plan_cache.peek(key)
        if hit:
            return entry[1], SOURCE_LOCAL

        redis_key = f"{settings.LEARNER_REDIS_KEY_PREFIX}:{state_center_id}:{department_id or '_'}:{designation_norm}"

        async def load() -> Tuple[str, Optional[bytes]]:
            # L2: Redis
            cached = await redis_manager.get(redis_key)
            if cached is not None:
                if cached == _NOT_FOUND:
                    return SOURCE_REDIS, None
                try:
                    return SOURCE_REDIS, zlib.decompress(cached)
                except zlib.error:
                    # Corrupt or unexpected value: ignore it and reload from the DB (overwrites it).
                    logger.warning(f"Invalid compressed value in Redis for {redis_key}, reloading from DB")

            # DB, then write to Redis in the background (the response does not wait for it)
            body = await self._load_from_db(state_center_id, department_id, designation)
            if body is None:
                redis_manager.set_in_background(
                    redis_key, _NOT_FOUND, settings.LEARNER_REDIS_TTL_SECONDS
                )
            else:
                redis_manager.set_in_background(
                    redis_key, zlib.compress(body, _ZLIB_LEVEL), settings.LEARNER_REDIS_TTL_SECONDS
                )
            return SOURCE_DB, body

        # L1 miss: single-flight loader (one Redis/DB load per key at a time). Requests that
        # waited on another request's load report that load's source (REDIS or DB).
        source, body = await learner_plan_cache.get_or_load(key, load)
        return body, source

    async def _load_from_db(
        self,
        state_center_id: str,
        department_id: Optional[str],
        designation: str,
    ) -> Optional[bytes]:
        async with sessionmanager.session() as db:
            row = await crud_learner.get_latest_published_plan(
                db=db,
                state_center_id=state_center_id,
                department_id=department_id,
                designation=designation,
                plan_year=current_plan_year(),
            )
        if row is None:
            return None
        plan = LearnerCbpPlanResponse(
            result=LearnerCbpPlanResult(
                cbp_plan_id=str(row.igot_cbp_plan_id) if row.igot_cbp_plan_id else None,
                state_center_id=row.state_center_id,
                state_center_name=row.state_center_name,
                department_id=row.department_id,
                department_name=row.department_name,
                designation_name=row.designation_name,
                competencies=_group_by_competency(row.cbp_plan_data),
            )
        )
        return plan.model_dump_json().encode()


learner_controller = LearnerController()
