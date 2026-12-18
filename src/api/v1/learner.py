"""
Learner API endpoints (consumed by the learner portal).
Read-only and high-traffic: served from local cache -> Redis -> DB.
"""
from typing import Optional
from fastapi import APIRouter, HTTPException, Query, Response, status

from ...core.logger import logger
from ...controller.learner import learner_controller
from ...schemas.learner import LearnerCbpPlanResponse

# Pre-encoded empty result: "no plan" can be the most common answer, so it is encoded once (200).
_EMPTY_BODY = b'{"result":{}}'

router = APIRouter(
    prefix="/learner",
    tags=["Learner"],
)


@router.get(
    "/cbp-plan",
    response_model=LearnerCbpPlanResponse,
    responses={200: {"description": "The plan details and its competencies; `result` is an empty object when there is no published plan"}},
)
async def get_published_cbp_plan(
    state_center_id: str = Query(..., min_length=1, max_length=255, description="State / centre ID"),
    department_id: Optional[str] = Query(
        None, max_length=255,
        description="Department ID. Leave empty for state/ministry-level plans (department_id IS NULL).",
    ),
    designation: str = Query(..., min_length=1, max_length=255, description="Designation name (case-insensitive)"),
):
    """
    Return the latest published CBP plan for the given state/centre, department and designation.
    Only items whose request and item are both APPROVED are considered.
    Returns 200 with an empty result object when there is no published plan.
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

    return Response(content=_EMPTY_BODY if body is None else body, media_type="application/json")
