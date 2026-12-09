"""
Read-only queries for learner-facing endpoints.
Kept to a single indexed SELECT that returns only the columns the response needs
(no ORM relationship loading), so it stays cheap under high request rates.
"""
from typing import Optional

from sqlalchemy import and_, func, select
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.mdo_approval import ApprovalRequestRead, ApprovalRequestItemRead
from ..schemas.comman import ApprovalStatus, ApprovalItemStatus


# Whitespace for the SQL-side normalization: \s plus the non-breaking space (U+00A0),
# which Postgres \s does not match. Python's str.split() already treats both as whitespace.
_SQL_WHITESPACE = "[\\s\u00a0]+"


def normalize_designation(designation: str) -> str:
    """Trim, collapse all whitespace to single spaces and lower-case (matches _sql_normalized)."""
    return " ".join(designation.split()).lower()


def _sql_normalized(column):
    """SQL: collapse every whitespace run (spaces, tabs, newlines, NBSP) to one space, then trim."""
    return func.btrim(func.regexp_replace(column, _SQL_WHITESPACE, " ", "g"))


class CRUDLearner:

    async def get_latest_published_plan(
        self,
        db: AsyncSession,
        state_center_id: str,
        department_id: Optional[str],
        designation: str,
    ) -> Optional[Row]:
        """
        Return the most recently approved plan item for the given state/centre,
        department and designation, or None.

        Approved = request APPROVED + item APPROVED; the latest is chosen by the
        request's updated_at (set when the MDO publishes). When department_id is
        None, only state/ministry-level requests (department_id IS NULL) are matched.

        The designation is matched against the name used for publishing on iGOT
        (igot_designation_name, falling back to designation_name), case-insensitively.
        """
        ar, ari = ApprovalRequestRead, ApprovalRequestItemRead

        # iGOT name if it has any non-whitespace content, else the designation name; both normalized.
        designation_expr = func.coalesce(
            func.nullif(_sql_normalized(ari.igot_designation_name), ""),
            _sql_normalized(ari.designation_name),
        )
        department_cond = (
            ar.department_id == department_id if department_id else ar.department_id.is_(None)
        )

        stmt = (
            select(
                ar.state_center_id,
                ar.state_center_name,
                ar.department_id,
                ar.department_name,
                designation_expr.label("designation_name"),
                ari.competencies,
                ari.cbp_plan_data,
            )
            .select_from(ar)
            .join(ari, ari.approval_request_id == ar.id)
            .where(
                and_(
                    ar.state_center_id == state_center_id,
                    department_cond,
                    ar.status == ApprovalStatus.APPROVED,
                    ari.status == ApprovalItemStatus.APPROVED,
                    func.lower(designation_expr) == normalize_designation(designation),
                )
            )
            .order_by(ar.updated_at.desc(), ari.created_at.desc())
            .limit(1)
        )

        result = await db.execute(stmt)
        return result.first()


crud_learner = CRUDLearner()
