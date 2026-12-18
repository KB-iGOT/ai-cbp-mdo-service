"""
Pydantic schemas for learner-facing endpoints.
"""
from typing import List, Optional
from pydantic import BaseModel


class LearnerCourse(BaseModel):
    identifier: str
    name: Optional[str] = None


class LearnerCompetency(BaseModel):
    """One competency (area, theme, sub-theme) of the plan, with the plan's courses that cover it."""
    competencyAreaRefId: Optional[str] = None
    competencyThemeRefId: Optional[str] = None
    competencySubThemeRefId: Optional[str] = None
    courses: List[LearnerCourse] = []


class LearnerCbpPlanResult(BaseModel):
    """Plan details and competencies (`result` is an empty object when there is no published plan)."""
    cbp_plan_id: Optional[str] = None
    state_center_id: Optional[str] = None
    state_center_name: Optional[str] = None
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    designation_name: Optional[str] = None
    competencies: List[LearnerCompetency] = []


class LearnerCbpPlanResponse(BaseModel):
    """Latest CBP plan published for the current financial year, grouped by competency."""
    result: LearnerCbpPlanResult
