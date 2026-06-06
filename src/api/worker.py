"""Celery application and task definitions."""

from celery import Celery

from src.core.config import settings
from src.core.logging import get_logger

logger = get_logger(__name__)

celery = Celery(
    "llm_conductor",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
)

# Let Celery's logs flow through our root logging config (set up by get_logger) instead of
# Celery replacing the root logger with its own handlers/format.
celery.conf.worker_hijack_root_logger = False


@celery.task(name="ping")
def ping() -> str:
    """Trivial health-check task.

    Returns:
        The string `"pong"`.
    """
    logger.info("ping task executed")
    return "pong"
