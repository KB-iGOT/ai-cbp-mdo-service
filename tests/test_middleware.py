import asyncio
from unittest.mock import MagicMock

import pytest

from src.core import middleware as middleware_module
from src.core.middleware import APILoggingMiddleware, _client_ip


@pytest.fixture
def mock_logger(monkeypatch):
    log = MagicMock()
    monkeypatch.setattr(middleware_module, "logger", log)
    return log


def http_scope(headers=(), client=("10.0.0.1", 5000), path="/v1/learner/cbp-plan"):
    return {
        "type": "http",
        "method": "GET",
        "path": path,
        "http_version": "1.1",
        "headers": list(headers),
        "client": client,
    }


def app_returning(status):
    async def app(scope, receive, send):
        await send({"type": "http.response.start", "status": status, "headers": []})
        await send({"type": "http.response.body", "body": b"{}"})
    return app


def run(middleware, scope):
    sent = []

    async def receive():
        return {"type": "http.request"}

    async def send(message):
        sent.append(message)

    asyncio.run(middleware(scope, receive, send))
    return sent


def test_logs_request_and_passes_messages_through(mock_logger):
    sent = run(APILoggingMiddleware(app_returning(404)), http_scope())

    assert [m["type"] for m in sent] == ["http.response.start", "http.response.body"]
    line = mock_logger.info.call_args.args[0]
    assert line.startswith("10.0.0.1 | GET | /v1/learner/cbp-plan | HTTP/1.1 | 404 | ")
    assert line.endswith("ms")
    assert mock_logger.info.call_args.kwargs["extra"] == {"client_ip": "10.0.0.1"}


def test_logs_500_and_reraises_when_app_fails(mock_logger):
    async def failing_app(scope, receive, send):
        raise RuntimeError("boom")

    with pytest.raises(RuntimeError):
        run(APILoggingMiddleware(failing_app), http_scope())

    assert "| 500 |" in mock_logger.info.call_args.args[0]


def test_non_http_scope_is_passed_through_without_logging(mock_logger):
    called = []

    async def app(scope, receive, send):
        called.append(scope["type"])

    run(APILoggingMiddleware(app), {"type": "lifespan"})

    assert called == ["lifespan"]
    mock_logger.info.assert_not_called()


def test_missing_http_version_is_logged_as_unknown(mock_logger):
    scope = http_scope()
    del scope["http_version"]

    run(APILoggingMiddleware(app_returning(200)), scope)

    assert "HTTP/unknown" in mock_logger.info.call_args.args[0]


@pytest.mark.parametrize(
    "headers, client, expected",
    [
        ([(b"x-forwarded-for", b"203.0.113.5, 10.0.0.2")], ("10.0.0.1", 1), "203.0.113.5"),
        ([(b"x-real-ip", b" 198.51.100.7 ")], ("10.0.0.1", 1), "198.51.100.7"),
        ([(b"x-real-ip", b"198.51.100.7"), (b"x-forwarded-for", b"203.0.113.5")], None, "203.0.113.5"),
        ([(b"user-agent", b"curl")], ("10.0.0.1", 1), "10.0.0.1"),
        ([], None, "unknown"),
    ],
)
def test_client_ip(headers, client, expected):
    assert _client_ip(http_scope(headers=headers, client=client)) == expected
