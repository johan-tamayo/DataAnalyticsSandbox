"""Add up_to_message_id and expires_at to shared_experiments

Revision ID: 003
Revises: 002
Create Date: 2026-03-19 00:00:00.000000

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "shared_experiments",
        sa.Column("up_to_message_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "shared_experiments_up_to_message_id_fkey",
        "shared_experiments",
        "messages",
        ["up_to_message_id"],
        ["id"],
    )

    op.add_column(
        "shared_experiments",
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
    )

    # For any existing rows, set up_to_message_id to NULL (they won't have it)
    # and expires_at to now (effectively expired).  New rows will always have both.
    op.execute("UPDATE shared_experiments SET expires_at = now() WHERE expires_at IS NULL")

    op.alter_column("shared_experiments", "expires_at", nullable=False)

    # Flip the default for is_public to True for new share links
    op.alter_column(
        "shared_experiments",
        "is_public",
        server_default=sa.text("true"),
    )


def downgrade() -> None:
    op.drop_constraint(
        "shared_experiments_up_to_message_id_fkey",
        "shared_experiments",
        type_="foreignkey",
    )
    op.drop_column("shared_experiments", "up_to_message_id")
    op.drop_column("shared_experiments", "expires_at")
    op.alter_column(
        "shared_experiments",
        "is_public",
        server_default=sa.text("false"),
    )
