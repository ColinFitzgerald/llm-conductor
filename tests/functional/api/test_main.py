"""Functional tests for src/api/main.py, exercised through the HTTP layer.

The database connectivity check is injected via `get_database_ok` and overridden here
so these tests stay deterministic without a live database.
"""

from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager

import pytest
import src.api.main as main_module
from fastapi.testclient import TestClient
from src.api.main import app, get_database_ok


@pytest.fixture
def db_ok() -> Iterator[None]:
    app.dependency_overrides[get_database_ok] = lambda: True
    yield
    app.dependency_overrides.pop(get_database_ok, None)


@pytest.fixture
def db_down() -> Iterator[None]:
    app.dependency_overrides[get_database_ok] = lambda: False
    yield
    app.dependency_overrides.pop(get_database_ok, None)


def test_liveness_always_ok(client: TestClient) -> None:
    # Liveness has no dependencies, so it should be 200 even with no DB override.
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_ok_when_database_up(client: TestClient, db_ok: None) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_degraded_when_database_down(client: TestClient, db_down: None) -> None:
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "degraded", "database": "down"}


def test_openapi_docs_available(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert response.json()["info"]["title"] == "LLM Conductor"


# --- /tasks endpoints (Celery mocked so no broker is needed) -----------------------------


def test_enqueue_ping_returns_task_id(client: TestClient, monkeypatch) -> None:
    class _Task:
        id = "fake-task-id"

    monkeypatch.setattr(main_module.ping, "delay", lambda: _Task())
    response = client.post("/tasks/ping")
    assert response.status_code == 202
    assert response.json() == {"task_id": "fake-task-id"}


def test_task_status_reports_result(client: TestClient, monkeypatch) -> None:
    class _Result:
        status = "SUCCESS"
        result = "pong"

        def ready(self) -> bool:
            return True

    monkeypatch.setattr(main_module, "AsyncResult", lambda task_id, app: _Result())
    response = client.get("/tasks/abc123")
    assert response.status_code == 200
    assert response.json() == {"task_id": "abc123", "status": "SUCCESS", "result": "pong"}


# --- get_database_ok (db_session mocked so no real DB is needed) --------------------------


async def test_get_database_ok_true(monkeypatch) -> None:
    class _Session:
        async def execute(self, _query) -> None:
            return None

    @asynccontextmanager
    async def _fake_session() -> AsyncIterator[_Session]:
        yield _Session()

    monkeypatch.setattr(main_module, "db_session", _fake_session)
    assert await main_module.get_database_ok() is True


async def test_get_database_ok_false_on_error(monkeypatch) -> None:
    class _Session:
        async def execute(self, _query) -> None:
            raise RuntimeError("db down")

    @asynccontextmanager
    async def _fake_session() -> AsyncIterator[_Session]:
        yield _Session()

    monkeypatch.setattr(main_module, "db_session", _fake_session)
    assert await main_module.get_database_ok() is False
