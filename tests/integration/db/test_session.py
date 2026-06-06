"""Integration tests for src/db/session.py against a real ParadeDB instance.

A throwaway ParadeDB container is started for the session (see ../conftest.py) and the
app's engine / session factory are repointed at it, so these tests exercise the real
async database layer. They are skipped automatically when Docker is unavailable.
"""

import pytest
import src.db.session as db_session_module
from sqlalchemy import text
from src.db.session import db_session

pytestmark = pytest.mark.integration


async def test_engine_select_one() -> None:
    # db_session_module.engine is repointed at the container by the conftest fixture.
    async with db_session_module.engine.connect() as conn:
        result = await conn.execute(text("SELECT 1"))
        assert result.scalar() == 1


async def test_db_session_select_one() -> None:
    async with db_session() as session:
        result = await session.execute(text("SELECT 1"))
        assert result.scalar() == 1


async def test_db_session_rolls_back_and_reraises_on_error() -> None:
    # An error inside the block must propagate (after the session rolls back & closes).
    with pytest.raises(ValueError, match="boom"):
        async with db_session() as session:
            await session.execute(text("SELECT 1"))
            raise ValueError("boom")
