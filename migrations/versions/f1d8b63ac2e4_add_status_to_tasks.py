"""Add the status column to tasks."""

import sqlalchemy as sa
from alembic import op

revision: str = "f1d8b63ac2e4"  # pragma: allowlist secret
down_revision: str = "6a2c01fd93e7"  # pragma: allowlist secret
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.add_column(
        "tasks",
        sa.Column("status", sa.String(20), nullable=False, server_default="new"),
    )


def downgrade() -> None:
    op.drop_column("tasks", "status")
