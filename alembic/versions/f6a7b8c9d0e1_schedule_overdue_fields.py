"""schedule overdue fields

Revision ID: f6a7b8c9d0e1
Revises: e5f6a7b8c9d0
Create Date: 2026-08-29 20:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "f6a7b8c9d0e1"
down_revision: Union[str, Sequence[str], None] = "e5f6a7b8c9d0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("contracts", sa.Column("created_at", sa.String(length=64), nullable=True))
    op.add_column("schedule_items", sa.Column("due_date", sa.String(length=32), nullable=True))
    op.add_column(
        "schedule_items",
        sa.Column("fine_amount", sa.String(length=32), nullable=False, server_default="0.00"),
    )
    op.add_column(
        "schedule_items",
        sa.Column("penalty_amount", sa.String(length=32), nullable=False, server_default="0.00"),
    )
    op.add_column(
        "schedule_items",
        sa.Column("penalty_accrued_through", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "schedule_items",
        sa.Column("overdue_since", sa.String(length=32), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("schedule_items", "overdue_since")
    op.drop_column("schedule_items", "penalty_accrued_through")
    op.drop_column("schedule_items", "penalty_amount")
    op.drop_column("schedule_items", "fine_amount")
    op.drop_column("schedule_items", "due_date")
    op.drop_column("contracts", "created_at")
