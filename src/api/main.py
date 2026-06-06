"""FastAPI application entry point."""

from celery.result import AsyncResult
from fastapi import Depends, FastAPI, Response, status
from sqlalchemy import text

from src.api.worker import celery, ping
from src.core.logging import get_logger
from src.db.session import db_session

logger = get_logger(__name__)

app = FastAPI(title="LLM Conductor", version="0.1.0")


async def get_database_ok() -> bool:
    """Check database connectivity with a trivial query.

    Returns:
        `True` if the database answers `SELECT 1`, `False` otherwise.
    """
    try:
        async with db_session() as session:
            await session.execute(text("SELECT 1"))
        return True
    except Exception:
        logger.exception("database health check failed")
        return False


@app.get("/health/live")
async def liveness() -> dict[str, str]:
    """Liveness probe: reports only that the process is up (no dependencies checked).

    Returns:
        A mapping reporting the service status.
    """
    return {"status": "ok"}


@app.get("/health")
async def health_check(
    response: Response,
    database_ok: bool = Depends(get_database_ok),
) -> dict[str, str]:
    """Readiness probe that includes a database connectivity check.

    Responds with HTTP 503 when the database is unreachable so orchestrators can tell
    a degraded instance from a healthy one.

    Args:
        response: The outgoing response, used to set a 503 status when degraded.
        database_ok: Result of the database connectivity check (injected).

    Returns:
        A mapping with the overall status and the database sub-status.
    """
    if not database_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ok" if database_ok else "degraded",
        "database": "ok" if database_ok else "down",
    }


@app.post("/tasks/ping", status_code=202)
async def enqueue_ping() -> dict[str, str]:
    """Enqueue the `ping` Celery task.

    Returns:
        A mapping containing the queued task id.
    """
    task = ping.delay()
    return {"task_id": task.id}


@app.get("/tasks/{task_id}")
async def task_status(task_id: str) -> dict[str, object]:
    """Report the status and result of a previously queued task.

    Args:
        task_id: The Celery task id returned when the task was enqueued.

    Returns:
        A mapping with the task id, status and result (when available).
    """
    result = AsyncResult(task_id, app=celery)
    return {
        "task_id": task_id,
        "status": result.status,
        "result": result.result if result.ready() else None,
    }
