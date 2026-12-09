import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from sqlalchemy.dialects import postgresql

from src.crud.learner import crud_learner, normalize_designation


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("Office Assistant", "office assistant"),
        ("  OFFICE   Assistant  ", "office assistant"),
        ("Office\tAssistant\n", "office assistant"),
        ("Office Assistant", "office assistant"),
        ("   ", ""),
    ],
)
def test_normalize_designation(raw, expected):
    assert normalize_designation(raw) == expected


def run_query(department_id, row="ROW"):
    """Run the query against a mock session; return (result, compiled SQL, bound params)."""
    result = MagicMock()
    result.first.return_value = row
    db = MagicMock()
    db.execute = AsyncMock(return_value=result)

    returned = asyncio.run(
        crud_learner.get_latest_published_plan(
            db=db, state_center_id="S1", department_id=department_id, designation="  Office  ASSISTANT "
        )
    )
    stmt = db.execute.await_args.args[0]
    compiled = stmt.compile(dialect=postgresql.dialect())
    return returned, str(compiled), compiled.params


def test_returns_first_row():
    returned, _, _ = run_query("D1", row="ROW")
    assert returned == "ROW"


def test_returns_none_when_no_plan():
    returned, _, _ = run_query("D1", row=None)
    assert returned is None


def test_department_filter_uses_given_department():
    _, sql, params = run_query("D1")
    assert "approval_requests.department_id = %(department_id_1)s" in sql
    assert params["department_id_1"] == "D1"
    assert "department_id IS NULL" not in sql


def test_no_department_matches_state_level_plans_only():
    _, sql, _ = run_query(None)
    assert "approval_requests.department_id IS NULL" in sql


def test_only_approved_latest_plan_and_normalized_designation():
    _, sql, params = run_query("D1")
    assert "approval_requests.status = %(status_1)s" in sql
    assert "approval_request_items.status = %(status_2)s" in sql
    assert str(params["status_1"]).endswith("APPROVED")
    assert str(params["status_2"]).endswith("APPROVED")
    assert params["state_center_id_1"] == "S1"
    # Designation compared case/whitespace-insensitively against the iGOT name, falling back to designation_name
    assert "normalize" not in sql
    assert "coalesce(nullif(btrim(regexp_replace(approval_request_items.igot_designation_name" in sql
    assert "btrim(regexp_replace(approval_request_items.designation_name" in sql
    assert "office assistant" in params.values()
    assert "ORDER BY approval_requests.updated_at DESC, approval_request_items.created_at DESC" in sql
    assert "LIMIT" in sql
