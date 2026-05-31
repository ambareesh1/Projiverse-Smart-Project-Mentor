"""Add review workflow fields for admin content moderation."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003_review_fields"
down_revision: Union[str, None] = "002_seed_data"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

review_status_enum = sa.Enum(
    "pending",
    "approved",
    "needs_changes",
    name="review_status",
)


def upgrade() -> None:
    bind = op.get_bind()
    review_status_enum.create(bind, checkfirst=True)

    op.add_column(
        "projects",
        sa.Column(
            "review_status",
            review_status_enum,
            nullable=False,
            server_default="pending",
        ),
    )
    op.create_index("ix_projects_review_status", "projects", ["review_status"])

    op.add_column(
        "project_explanations",
        sa.Column(
            "review_status",
            review_status_enum,
            nullable=False,
            server_default="pending",
        ),
    )
    op.add_column(
        "project_explanations",
        sa.Column("ai_confidence", sa.Float(), nullable=True),
    )

    op.add_column(
        "project_glossary_terms",
        sa.Column(
            "is_hidden",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )


def downgrade() -> None:
    op.drop_column("project_glossary_terms", "is_hidden")
    op.drop_column("project_explanations", "ai_confidence")
    op.drop_column("project_explanations", "review_status")
    op.drop_index("ix_projects_review_status", table_name="projects")
    op.drop_column("projects", "review_status")
    review_status_enum.drop(op.get_bind(), checkfirst=True)
