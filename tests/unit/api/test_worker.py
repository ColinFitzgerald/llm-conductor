"""Unit tests for src/api/worker.py."""

from src.api.worker import ping


def test_ping_task_returns_pong() -> None:
    # Calling the task directly executes its body synchronously.
    assert ping() == "pong"
