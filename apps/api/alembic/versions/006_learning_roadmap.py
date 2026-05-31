"""Add learning roadmap enum value and progress table."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "006_learning_roadmap"
down_revision: Union[str, None] = "005_upload_security_scan"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "ALTER TYPE explanation_section_type ADD VALUE IF NOT EXISTS 'learning_roadmap'",
    )

    op.create_table(
        "project_learning_progress",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("project_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("step_key", sa.String(length=128), nullable=False),
        sa.Column("understood_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id",
            "user_id",
            "step_key",
            name="uq_project_learning_progress_user_step",
        ),
    )
    op.create_index(
        "ix_project_learning_progress_project_id",
        "project_learning_progress",
        ["project_id"],
    )
    op.create_index(
        "ix_project_learning_progress_user_id",
        "project_learning_progress",
        ["user_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_project_learning_progress_user_id", table_name="project_learning_progress")
    op.drop_index("ix_project_learning_progress_project_id", table_name="project_learning_progress")
    op.drop_table("project_learning_progress")
