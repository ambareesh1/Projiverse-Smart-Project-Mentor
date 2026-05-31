"""Initial database schema — all Project Mentor AI tables."""

from typing import Sequence, Union

import app.models  # noqa: F401 — register models on Base.metadata
from alembic import op
from app.db.base import Base

revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind)
