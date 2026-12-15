"""
Pydantic schemas for learner-facing endpoints.
"""
from typing import List, Optional
from pydantic import BaseModel


class LearnerCourseCompetency(BaseModel):
    competencyAreaRefId: Optional[str] = None
    competencyThemeRefId: Optional[str] = None
    competencySubThemeRefId: Optional[str] = None


class LearnerCourse(BaseModel):
    identifier: str
    name: Optional[str] = None
    competencies: List[LearnerCourseCompetency] = []


class LearnerCbpPlan(BaseModel):
    """Latest approved CBP plan for a state/centre, department and designation."""
    cbp_plan_id: Optional[str] = None
    state_center_id: str
    state_center_name: str
    department_id: Optional[str] = None
    department_name: Optional[str] = None
    designation_name: str
    cbp_plan_data: List[LearnerCourse] = []
