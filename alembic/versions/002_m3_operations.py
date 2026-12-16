"""Milestone 3 operations columns and indexes (preserves existing rows).

Revision ID: 002_m3_ops
Revises: 001_initial
Create Date: 2025-02-01 00:00:00.000000

"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002_m3_ops"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("assets", sa.Column("notes", sa.Text(), nullable=True))
    op.create_index("ix_assets_status", "assets", ["status"])

    op.add_column(
        "change_requests",
        sa.Column("applied_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "change_requests",
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_change_requests_status", "change_requests", ["status"])


def downgrade() -> None:
    op.drop_index("ix_change_requests_status", table_name="change_requests")
    op.drop_column("change_requests", "verified_at")
    op.drop_column("change_requests", "applied_at")
    op.drop_index("ix_assets_status", table_name="assets")
    op.drop_column("assets", "notes")
