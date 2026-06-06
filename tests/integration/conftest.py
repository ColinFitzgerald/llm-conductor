"""Integration-test fixtures.

Spins up a throwaway ParadeDB (Postgres) container once per test session via
testcontainers, applies the Alembic migrations to it, and repoints the application's
engine and session factory at it — so the integration tests exercise the real database
layer against the same image we run in production. If Docker / testcontainers is
unavailable, the integration tests are skipped rather than failed.
"""

import asyncio
from collections.abc import Iterator

import pytest
import src.db.session as db_session_module
from alembic import command
from alembic.config import Config
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from src.core.config import settings

# Match the image used in compose.yaml / production so we test real ParadeDB behaviour.
PARADEDB_IMAGE = "paradedb/paradedb:latest-pg17"


@pytest.fixture(scope="session")
def _database_url() -> Iterator[str]:
    """Start an ephemeral ParadeDB container and yield its async connection URL."""
    try:
        from testcontainers.postgres import PostgresContainer

        postgres = PostgresContainer(PARADEDB_IMAGE, driver="psycopg")
        postgres.start()
    except Exception as exc:  # Docker daemon down, image unavailable, lib missing, etc.
        pytest.skip(f"Docker/testcontainers unavailable: {exc}")

    try:
        yield postgres.get_connection_url()
    finally:
        postgres.stop()


@pytest.fixture(scope="session", autouse=True)
def _bind_app_to_container(_database_url: str) -> Iterator[None]:
    """Point settings + the app engine/session factory at the container and migrate it."""
    original_url = settings.database_url
    original_engine = db_session_module.engine
    original_factory = db_session_module.async_session_factory

    # Alembic runs synchronously and env.py reads settings.database_url, so set it first.
    settings.database_url = _database_url
    command.upgrade(Config("alembic.ini"), "head")

    engine = create_async_engine(_database_url, pool_pre_ping=True)
    db_session_module.engine = engine
    db_session_module.async_session_factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )

    try:
        yield
    finally:
        asyncio.run(engine.dispose())
        db_session_module.engine = original_engine
        db_session_module.async_session_factory = original_factory
        settings.database_url = original_url
