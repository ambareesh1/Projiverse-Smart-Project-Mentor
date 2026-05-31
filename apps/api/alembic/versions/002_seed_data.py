"""Seed test user and sample project."""

from typing import Sequence, Union

from alembic import op

revision: str = "002_seed_data"
down_revision: Union[str, None] = "001_initial_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    from app.db.base import SessionLocal
    from app.db.seed import seed

    db = SessionLocal()
    try:
        seed(db)
    finally:
        db.close()


def downgrade() -> None:
    from sqlalchemy import text

    op.execute(text("DELETE FROM users WHERE email = 'student@projiverse.dev'"))
