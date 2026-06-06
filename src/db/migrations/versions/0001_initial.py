"""initial migration (no-op)

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-05

Placeholder so Alembic has a base revision. Schema changes will be added in later
migrations once we have models we actually need.
"""

from collections.abc import Sequence

# revision identifiers, used by Alembic.
revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
