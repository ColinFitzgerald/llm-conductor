"""SQLAlchemy declarative base.

All ORM models inherit from `Base` so that their tables are registered on a
single `MetaData` instance, which Alembic uses as the autogenerate target.
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model."""
