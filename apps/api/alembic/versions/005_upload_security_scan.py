"""Add upload security scan result fields."""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "005_upload_security_scan"
down_revision: Union[str, None] = "004_job_failure_tracking"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "project_uploads",
        sa.Column("secrets_detected_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "project_uploads",
        sa.Column("secrets_redacted_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "project_uploads",
        sa.Column("dangerous_files_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "project_uploads",
        sa.Column("scan_findings", JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("project_uploads", "scan_findings")
    op.drop_column("project_uploads", "dangerous_files_count")
    op.drop_column("project_uploads", "secrets_redacted_count")
    op.drop_column("project_uploads", "secrets_detected_count")
