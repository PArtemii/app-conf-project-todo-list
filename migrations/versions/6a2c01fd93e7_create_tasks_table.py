"""Create the tasks table."""

import sqlalchemy as sa
from alembic import op

revision: str = "6a2c01fd93e7"  # pragma: allowlist secret
down_revision: str | None = None  # pragma: allowlist secret
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("title", sa.String(100), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("tasks")
