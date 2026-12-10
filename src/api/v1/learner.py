"""
Learner API endpoints (consumed by the learner portal).
Read-only and high-traffic: served from local cache -> Redis -> DB.
"""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from ...core.auth import require_role

from ...core.logger import logger
from ...controller.learner import learner_controller
from ...schemas.learner import LearnerCbpPlan

# Pre-encoded 404 body: "no plan" can be the most common answer, so it skips HTTPException handling.
_NOT_FOUND_BODY = b'{"detail":"No published CBP plan found"}'

router = APIRouter(
    prefix="/learner",
    tags=["Learner"],
)


@router.get(
    "/cbp-plan",
    response_model=LearnerCbpPlan,
    responses={404: {"description": "No published plan"}},
)
async def get_published_cbp_plan(
    state_center_id: str = Query(..., min_length=1, max_length=255, description="State / centre ID"),
    department_id: Optional[str] = Query(
        None, max_length=255,
        description="Department ID. Leave empty for state/ministry-level plans (department_id IS NULL).",
    ),
    designation: str = Query(..., min_length=1, max_length=255, description="Designation name (case-insensitive)"),
    # _auth: tuple = Depends(require_role(["PUBLIC"])),
):
    """
    Return the latest published CBP plan for the given state/centre, department and designation.
    Only items whose request and item are both APPROVED are considered.
    """
    try:
        body, source = await learner_controller.get_published_plan(
            state_center_id=state_center_id,
            department_id=department_id,
            designation=designation,
        )
    except Exception:
        logger.exception(
            f"Error fetching learner CBP plan (state={state_center_id}, dept={department_id}, designation={designation})"
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch CBP plan",
        )

    logger.info(
        f"Learner CBP plan | state_center_id={state_center_id} | department_id={department_id} "
        f"| designation={designation} | source={source} | found={body is not None}"
    )

    if body is None:
        return Response(content=_NOT_FOUND_BODY, status_code=status.HTTP_404_NOT_FOUND, media_type="application/json")

    return Response(content=body, media_type="application/json")
