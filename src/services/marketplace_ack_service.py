"""
Marketplace licence acknowledgement at MDO Approve & Publish (stage MDO_PUBLISH).

The MDO portal shows the "Marketplace courses included" pop-up when the request's
designations (after the MDO's own course add/remove) contain marketplace (Free/Paid)
courses. Before anything is sent to iGOT, publish:
  * raises 400 MARKETPLACE_ACK_REQUIRED (per-designation breakdown) if not acknowledged;
  * otherwise inserts one marketplace_acknowledgements row per designation with
    marketplace courses (shared event_id), referenced by
    approval_request_items.publisher_ack_id.
The CBP user's acknowledgement (submitter_ack_id and its rows) is never changed.

The marketplace check mirrors cbp-ai-service src/services/marketplace_ack_service.py;
keep them in sync. Only AI-recommended courses carry course_type, so courses the MDO
adds from KB search are never marketplace courses.
"""
import uuid
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional

from fastapi import HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession

from ..core.configs import settings
from ..models.marketplace_acknowledgement import AckActorType, AckStage, MarketplaceAcknowledgement

MARKETPLACE_ACK_REQUIRED = "MARKETPLACE_ACK_REQUIRED"
_FREE = "free"
_PAID = "paid"


@dataclass(frozen=True)
class AckActor:
    actor_id: str
    actor_type: str
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None


def mdo_user_actor(user_id: str, request: Optional[Request] = None) -> AckActor:
    """Actor for an MDO portal user (iGOT user id), with IP address and user agent."""
    ip, agent = None, None
    if request is not None:
        forwarded = request.headers.get("X-Forwarded-For")
        ip = forwarded.split(",")[0].strip() if forwarded else (request.client.host if request.client else None)
        agent = request.headers.get("User-Agent")
    return AckActor(actor_id=str(user_id), actor_type=AckActorType.MDO_USER,
                    ip_address=ip[:64] if ip else None, user_agent=agent)


def plan_courses(cbp_plan_data: Any) -> List[Dict[str, Any]]:
    """All selected courses of an item's cbp_plan_data (a list of plan snapshots)."""
    records = cbp_plan_data if isinstance(cbp_plan_data, list) else [cbp_plan_data] if cbp_plan_data else []
    return [c for r in records if isinstance(r, dict) for c in (r.get("selected_courses") or [])]


def marketplace_courses(courses: Optional[Iterable[Dict[str, Any]]]) -> Dict[str, str]:
    """Map identifier -> "free"/"paid" for the marketplace courses in a course list."""
    found: Dict[str, str] = {}
    for course in courses or []:
        if not isinstance(course, dict) or not course.get("identifier"):
            continue
        ctype = str(course.get("course_type") or "").strip().lower()
        if ctype in (_FREE, _PAID):
            found[str(course["identifier"])] = ctype
    return found


def summarize(marketplace: Dict[str, str]) -> Dict[str, Any]:
    types = list(marketplace.values())
    return {
        "course_identifiers": sorted(marketplace),
        "marketplace_count": len(types),
        "free_count": types.count(_FREE),
        "paid_count": types.count(_PAID),
    }


def ack_required_error(designations: List[Dict[str, Any]], total: Dict[str, str]) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail={
            "code": MARKETPLACE_ACK_REQUIRED,
            "message": "This plan includes marketplace courses. Please acknowledge that licence "
                       "availability is subject to confirmation by Karmayogi Bharat.",
            "designations": designations,
            "total": {"designation_count": len(designations), **summarize(total)},
        },
    )


async def record_publish_acks(
    db: AsyncSession,
    *,
    actor: AckActor,
    approval_request_id: uuid.UUID,
    items: List[Any],
    acknowledged: bool,
) -> Dict[uuid.UUID, uuid.UUID]:
    """
    Check and record the MDO's acknowledgement for the items being published.

    items: approval_request_items rows (id, source_role_mapping_id, designation_name,
    igot_designation_name, cbp_plan_data) that are about to be published.
    Rows are added and flushed, not committed: they are committed with the publish
    result, or rolled back if publishing fails as a whole.

    Returns {item_id: ack_id}; empty when no item has marketplace courses.
    Raises 400 MARKETPLACE_ACK_REQUIRED when acknowledgement is missing.
    """
    with_marketplace = []
    for item in items:
        marketplace = marketplace_courses(plan_courses(item.cbp_plan_data))
        if marketplace:
            with_marketplace.append((item, marketplace))
    if not with_marketplace:
        return {}

    if not acknowledged:
        total: Dict[str, str] = {}
        designations = []
        for item, marketplace in with_marketplace:
            total.update(marketplace)
            designations.append({
                "item_id": str(item.id),
                "designation_name": item.igot_designation_name or item.designation_name,
                **summarize(marketplace),
            })
        raise ack_required_error(designations, total)

    event_id = uuid.uuid4()
    acks = []
    for item, marketplace in with_marketplace:
        s = summarize(marketplace)
        acks.append(MarketplaceAcknowledgement(
            id=uuid.uuid4(),
            event_id=event_id,
            stage=AckStage.MDO_PUBLISH,
            actor_id=actor.actor_id,
            actor_type=actor.actor_type,
            role_mapping_id=item.source_role_mapping_id,
            approval_request_id=approval_request_id,
            approval_request_item_id=item.id,
            ack_type="MARKETPLACE_LICENCE",
            ack_version=settings.MARKETPLACE_ACK_VERSION,
            course_identifiers=s["course_identifiers"],
            free_count=s["free_count"],
            paid_count=s["paid_count"],
            ip_address=actor.ip_address,
            user_agent=actor.user_agent,
        ))
    db.add_all(acks)
    await db.flush()
    return {ack.approval_request_item_id: ack.id for ack in acks}
