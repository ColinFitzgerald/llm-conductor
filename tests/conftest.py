"""Shared pytest fixtures and pytest-asyncio configuration."""

import asyncio
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient
from src.api.main import app


def pytest_asyncio_loop_factories() -> dict[str, Callable[[], asyncio.AbstractEventLoop]]:
    """Run async tests on a SelectorEventLoop.

    psycopg's async mode rejects Windows' default ProactorEventLoop; a SelectorEventLoop
    works there and is already the default on Linux, so we use it on every platform.
    """
    return {"selector": asyncio.SelectorEventLoop}


@pytest.fixture
def client() -> TestClient:
    """Return a FastAPI test client for the application."""
    return TestClient(app)
