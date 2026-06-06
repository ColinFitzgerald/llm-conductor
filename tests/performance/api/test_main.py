"""Performance tests for src/api/main.py.

A coarse latency budget for the health endpoint, served in-process via TestClient.
Adjust the threshold as the endpoint grows more expensive.
"""

import time
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from src.api.main import app, get_database_ok

pytestmark = pytest.mark.performance

REQUESTS = 200
MAX_AVG_SECONDS = 0.02


@pytest.fixture
def db_ok() -> Iterator[None]:
    # Stub the DB check so we measure endpoint overhead, not connection latency.
    app.dependency_overrides[get_database_ok] = lambda: True
    yield
    app.dependency_overrides.pop(get_database_ok, None)


def test_health_average_latency(client: TestClient, db_ok: None) -> None:
    # Warm up so import/first-call costs don't skew the measurement.
    client.get("/health")

    start = time.perf_counter()
    for _ in range(REQUESTS):
        response = client.get("/health")
        assert response.status_code == 200
    elapsed = time.perf_counter() - start

    average = elapsed / REQUESTS
    assert average < MAX_AVG_SECONDS, f"health endpoint too slow: {average * 1000:.2f} ms avg"
