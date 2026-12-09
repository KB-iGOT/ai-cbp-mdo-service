from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.v1 import learner as learner_api
from src.controller.learner import SOURCE_DB, SOURCE_LOCAL

URL = "/v1/learner/cbp-plan"
PLAN = b'{"state_center_id":"S1","designation_name":"Office Assistant"}'
PARAMS = {"state_center_id": "S1", "department_id": "D1", "designation": "Office Assistant"}


def build_app(bypass_auth: bool = True) -> FastAPI:
    app = FastAPI()
    app.include_router(learner_api.router, prefix="/v1")
    if bypass_auth:
        route = next(r for r in app.routes if getattr(r, "path", None) == URL)
        auth_dependency = route.dependant.dependencies[-1].call
        app.dependency_overrides[auth_dependency] = lambda: ("user-id", "token")
    return app


@pytest.fixture
def get_plan(monkeypatch):
    mock = AsyncMock(return_value=(PLAN, SOURCE_DB))
    monkeypatch.setattr(learner_api.learner_controller, "get_published_plan", mock)
    return mock


@pytest.fixture
def mock_logger(monkeypatch):
    log = MagicMock()
    monkeypatch.setattr(learner_api, "logger", log)
    return log


@pytest.fixture
def client():
    return TestClient(build_app(), raise_server_exceptions=False)


def test_returns_plan(client, get_plan, mock_logger):
    response = client.get(URL, params=PARAMS)

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.content == PLAN
    get_plan.assert_awaited_once_with(state_center_id="S1", department_id="D1", designation="Office Assistant")
    log_line = mock_logger.info.call_args.args[0]
    assert "source=DB" in log_line and "found=True" in log_line


def test_department_is_optional(client, get_plan, mock_logger):
    get_plan.return_value = (PLAN, SOURCE_LOCAL)

    response = client.get(URL, params={"state_center_id": "S1", "designation": "Office Assistant"})

    assert response.status_code == 200
    get_plan.assert_awaited_once_with(state_center_id="S1", department_id=None, designation="Office Assistant")


def test_returns_404_when_no_published_plan(client, get_plan, mock_logger):
    get_plan.return_value = (None, SOURCE_DB)

    response = client.get(URL, params=PARAMS)

    assert response.status_code == 404
    assert response.json() == {"detail": "No published CBP plan found"}
    assert "found=False" in mock_logger.info.call_args.args[0]


def test_returns_500_when_lookup_fails(client, get_plan, mock_logger):
    get_plan.side_effect = RuntimeError("db down")

    response = client.get(URL, params=PARAMS)

    assert response.status_code == 500
    assert response.json() == {"detail": "Failed to fetch CBP plan"}
    mock_logger.exception.assert_called_once()


@pytest.mark.parametrize(
    "params, field",
    [
        ({"designation": "Clerk"}, "state_center_id"),
        ({"state_center_id": "S1"}, "designation"),
        ({"state_center_id": "S1", "designation": ""}, "designation"),
        ({"state_center_id": "S1", "designation": "x" * 256}, "designation"),
        ({"state_center_id": "S1", "designation": "Clerk", "department_id": "d" * 256}, "department_id"),
    ],
)
def test_invalid_params_return_422(client, get_plan, params, field):
    response = client.get(URL, params=params)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["query", field]
    get_plan.assert_not_awaited()


def test_missing_token_returns_401(get_plan):
    client = TestClient(build_app(bypass_auth=False), raise_server_exceptions=False)

    response = client.get(URL, params=PARAMS)

    assert response.status_code == 401
    get_plan.assert_not_awaited()


def test_invalid_token_returns_401(get_plan):
    client = TestClient(build_app(bypass_auth=False), raise_server_exceptions=False)

    response = client.get(URL, params=PARAMS, headers={"x-authenticated-user-token": "not-a-jwt"})

    assert response.status_code == 401
    get_plan.assert_not_awaited()
