"""
Marketplace licence acknowledgement at MDO Approve & Publish (stage MDO_PUBLISH).

No database: the session, CRUD and iGOT calls are replaced with fakes.
"""
import asyncio
import uuid
from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from src.controller import mdo_approval as controller_module
from src.controller.mdo_approval import mdo_approval_controller
from src.models.marketplace_acknowledgement import AckStage
from src.schemas.comman import ApprovalItemStatus
from src.services import marketplace_ack_service as svc

X = {"identifier": "do_x"}
A = {"identifier": "ext_a", "course_type": "paid"}
B = {"identifier": "ext_b", "course_type": "Free"}
C = {"identifier": "ext_c", "course_type": "PAID"}
KB = {"identifier": "do_kb", "courseType": "Paid"}     # added by the MDO from KB search: not marketplace

MDO = svc.AckActor(actor_id="igot-mdo-123", actor_type="MDO_USER", ip_address="10.1.1.1", user_agent="pytest")


class FakeSession:
    def __init__(self):
        self.added = []
        self.flushed = 0

    def add_all(self, objs):
        self.added.extend(objs)

    async def flush(self):
        self.flushed += 1


def make_item(courses, status=ApprovalItemStatus.PENDING, name="Director", submitter_ack_id=None):
    return SimpleNamespace(
        id=uuid.uuid4(), source_role_mapping_id=uuid.uuid4(), designation_name=name,
        igot_designation_name=None, status=status, submitter_ack_id=submitter_ack_id,
        publisher_ack_id=None, cbp_plan_data=[{"id": str(uuid.uuid4()), "selected_courses": courses}],
    )


def record(db, items, acknowledged=True, request_id=None):
    return asyncio.run(svc.record_publish_acks(
        db, actor=MDO, approval_request_id=request_id or uuid.uuid4(), items=items, acknowledged=acknowledged,
    ))


# ── helpers ──────────────────────────────────────────────────────────────────

def test_plan_courses_reads_all_snapshots():
    data = [{"selected_courses": [X, A]}, {"selected_courses": [B]}, {"no_courses": True}]
    assert svc.plan_courses(data) == [X, A, B]
    assert svc.plan_courses({"selected_courses": [A]}) == [A]
    assert svc.plan_courses(None) == []


def test_marketplace_courses_case_insensitive_and_ignores_kb_added():
    assert svc.marketplace_courses([X, A, B, C, KB]) == {"ext_a": "paid", "ext_b": "free", "ext_c": "paid"}


def test_mdo_user_actor():
    req = SimpleNamespace(headers={"X-Forwarded-For": "5.6.7.8", "User-Agent": "Firefox"}, client=None)
    actor = svc.mdo_user_actor("igot-1", req)
    assert (actor.actor_id, actor.actor_type, actor.ip_address, actor.user_agent) == ("igot-1", "MDO_USER", "5.6.7.8", "Firefox")


# ── record_publish_acks ──────────────────────────────────────────────────────

def test_no_marketplace_records_nothing():
    db = FakeSession()
    assert record(db, [make_item([X, KB])], acknowledged=False) == {}
    assert db.added == []


def test_missing_ack_returns_per_designation_breakdown():
    db = FakeSession()
    items = [make_item([X, A, B, C], name="ACS"), make_item([X]), make_item([B], name="AS")]
    with pytest.raises(HTTPException) as exc:
        record(db, items, acknowledged=False)
    detail = exc.value.detail
    assert exc.value.status_code == 400 and detail["code"] == svc.MARKETPLACE_ACK_REQUIRED
    assert [(d["designation_name"], d["marketplace_count"], d["free_count"], d["paid_count"])
            for d in detail["designations"]] == [("ACS", 3, 1, 2), ("AS", 1, 1, 0)]
    assert (detail["total"]["designation_count"], detail["total"]["marketplace_count"]) == (2, 3)
    assert db.added == []


def test_rows_per_marketplace_designation_with_shared_event():
    db = FakeSession()
    request_id = uuid.uuid4()
    items = [make_item([X, A, B]), make_item([X]), make_item([C])]
    ack_ids = record(db, items, request_id=request_id)

    assert set(ack_ids) == {items[0].id, items[2].id}
    assert db.flushed == 1 and len(db.added) == 2
    assert len({a.event_id for a in db.added}) == 1
    first = next(a for a in db.added if a.approval_request_item_id == items[0].id)
    assert first.stage == AckStage.MDO_PUBLISH
    assert (first.actor_id, first.actor_type) == ("igot-mdo-123", "MDO_USER")
    assert (first.ip_address, first.user_agent) == ("10.1.1.1", "pytest")
    assert first.approval_request_id == request_id and first.role_mapping_id == items[0].source_role_mapping_id
    assert first.course_identifiers == ["ext_a", "ext_b"] and (first.free_count, first.paid_count) == (1, 1)
    assert first.cbp_plan_id is None


# ── publish(): ordering and pointers ─────────────────────────────────────────

@pytest.fixture
def publish_env(monkeypatch):
    """Fake request, CRUD and iGOT publish; records what publish() did."""
    env = SimpleNamespace(published=[], persisted=False, request=None)

    async def get_pending_for_update(db, request_id, mdo_id):
        return env.request

    async def persist(**kwargs):
        env.persisted = True
        return True

    async def publish_single_item(item, **kwargs):
        env.published.append(item.id)
        return {"item_id": str(item.id), "designation_name": item.designation_name,
                "status": "success", "plan_id": str(uuid.uuid4()), "error": None}

    crud = controller_module.crud_mdo_approval_request
    monkeypatch.setattr(crud, "get_pending_for_update", get_pending_for_update)
    monkeypatch.setattr(crud, "persist_approval_per_item", persist)
    monkeypatch.setattr(mdo_approval_controller, "_publish_single_item", publish_single_item)
    return env


def run_publish(env, items, acknowledged):
    env.request = SimpleNamespace(id=uuid.uuid4(), department_id=None, state_center_id="org-1", items=items)
    db = FakeSession()
    result = asyncio.run(mdo_approval_controller.publish(
        db=db, request_id=env.request.id, mdo_id="igot-mdo-123", plan_name="Plan",
        due_date=None, plan_year="2026-27", token="t", marketplace_acknowledged=acknowledged, ack_actor=MDO,
    ))
    return db, result


def test_publish_without_ack_fails_before_any_igot_call(publish_env):
    items = [make_item([X, A]), make_item([X])]
    with pytest.raises(HTTPException) as exc:
        run_publish(publish_env, items, acknowledged=False)
    assert exc.value.status_code == 400
    assert publish_env.published == [] and not publish_env.persisted
    assert all(i.publisher_ack_id is None for i in items)


def test_publish_with_ack_sets_publisher_and_keeps_submitter(publish_env):
    submitter = uuid.uuid4()
    with_mkt = make_item([X, A, B], submitter_ack_id=submitter)
    without = make_item([X])
    done = make_item([C], status=ApprovalItemStatus.APPROVED)       # not published again
    db, _ = run_publish(publish_env, [with_mkt, without, done], acknowledged=True)

    assert with_mkt.publisher_ack_id == db.added[0].id
    assert with_mkt.submitter_ack_id == submitter                   # CBP user's ack untouched
    assert without.publisher_ack_id is None and done.publisher_ack_id is None
    assert len(db.added) == 1
    assert publish_env.published == [with_mkt.id, without.id] and publish_env.persisted


def test_publish_without_marketplace_needs_no_ack(publish_env):
    items = [make_item([X, KB])]
    db, _ = run_publish(publish_env, items, acknowledged=False)
    assert db.added == [] and publish_env.published == [items[0].id]
