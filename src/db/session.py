"""Asynchronous database engine, connection pool and session management.

The engine is created once at import time and owns a connection pool
(SQLAlchemy's `AsyncAdaptedQueuePool`); sessions are short-lived and check
connections back into the pool when closed. Always acquire a session through the
`db_session()` async context manager so commit/rollback/close are handled for you:

    from src.db.session import db_session

    async with db_session() as session:
        session.add(obj)
        # committed automatically on a clean exit, rolled back on exception
"""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from src.core.config import settings

engine = create_async_engine(
    settings.database_url,
    pool_pre_ping=True,  # validate connections before use; transparently replace dead ones
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_recycle=settings.db_pool_recycle,
)

async_session_factory = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autoflush=False,
    expire_on_commit=False,  # keep attributes usable after commit (important for async)
)


@asynccontextmanager
async def db_session() -> AsyncGenerator[AsyncSession]:
    """Yield a transactional async database session.

    Commits when the `async with` block exits cleanly, rolls back if it raises, and
    always closes the session (returning its connection to the pool).

    Yields:
        An active `AsyncSession`.
    """
    session = async_session_factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
