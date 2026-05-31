"""Add failure tracking fields to processing jobs."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "004_job_failure_tracking"
down_revision: Union[str, None] = "003_review_fields"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "project_processing_jobs",
        sa.Column("failure_code", sa.String(length=64), nullable=True),
    )
    op.add_column(
        "project_processing_jobs",
        sa.Column(
            "retry_count",
            sa.Integer(),
            nullable=False,
            server_default="0",
        ),
    )


def downgrade() -> None:
    op.drop_column("project_processing_jobs", "retry_count")
    op.drop_column("project_processing_jobs", "failure_code")
