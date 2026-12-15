"""
Read-only queries for learner-facing endpoints.
Kept to a single indexed SELECT that returns only the columns the response needs
(no ORM relationship loading), so it stays cheap under high request rates.
"""
from datetime import date, datetime
from typing import Optional
from zoneinfo import ZoneInfo

from sqlalchemy import and_, func, select
from sqlalchemy.engine import Row
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.mdo_approval import ApprovalRequestRead, ApprovalRequestItemRead, MdoApproval
from ..schemas.comman import ApprovalStatus, ApprovalItemStatus


# Whitespace for the SQL-side normalization: \s plus the non-breaking space (U+00A0),
# which Postgres \s does not match. Python's str.split() already treats both as whitespace.
_SQL_WHITESPACE = "[\\s\u00a0]+"

IST = ZoneInfo("Asia/Kolkata")
# Indian financial year starts on 1 April.
_FY_START_MONTH = 4


def current_plan_year(today: Optional[date] = None) -> str:
    """Current financial year in the MDO portal's plan_year format (YYYY-YY), e.g. '2026-27'.

    April to March, in IST: 15 Dec 2026 -> '2026-27', 15 Feb 2027 -> '2026-27', 1 Apr 2027 -> '2027-28'.
    """
    today = today or datetime.now(IST).date()
    start = today.year if today.month >= _FY_START_MONTH else today.year - 1
    return f"{start}-{(start + 1) % 100:02d}"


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
        plan_year: str,
    ) -> Optional[Row]:
        """
        Return the most recently approved plan item for the given state/centre,
        department and designation, or None.

        Approved = request APPROVED + item APPROVED; the latest is chosen by the
        request's updated_at (set when the MDO publishes). When department_id is
        None, only state/ministry-level requests (department_id IS NULL) are matched.

        The designation is matched against the name used for publishing on iGOT
        (igot_designation_name, falling back to designation_name), case-insensitively.

        Only items published for plan_year (mdo_approval.plan_year, set by the MDO on
        publish) are matched; items with no mdo_approval row or no plan_year are skipped.
        Also returns mdo_approval.igot_cbp_plan_id, the plan ID created on iGOT.
        """
        ar, ari, ma = ApprovalRequestRead, ApprovalRequestItemRead, MdoApproval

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
                ari.cbp_plan_data,
                ma.igot_cbp_plan_id,
            )
            .select_from(ar)
            .join(ari, ari.approval_request_id == ar.id)
            .join(ma, ma.approval_request_item_id == ari.id)
            .where(
                and_(
                    ar.state_center_id == state_center_id,
                    department_cond,
                    ar.status == ApprovalStatus.APPROVED,
                    ari.status == ApprovalItemStatus.APPROVED,
                    func.lower(designation_expr) == normalize_designation(designation),
                    ma.plan_year == plan_year,
                )
            )
            .order_by(ar.updated_at.desc(), ari.created_at.desc(), ma.created_at.desc().nulls_last())
            .limit(1)
        )

        result = await db.execute(stmt)
        return result.first()


crud_learner = CRUDLearner()
