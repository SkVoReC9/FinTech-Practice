"""contract early repayment fields

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-08-29 20:50:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "a7b8c9d0e1f2"
down_revision: Union[str, Sequence[str], None] = "f6a7b8c9d0e1"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "contracts",
        sa.Column(
            "remaining_principal",
            sa.String(length=32),
            nullable=False,
            server_default="0.00",
        ),
    )
    op.add_column(
        "contracts",
        sa.Column(
            "unpaid_interest",
            sa.String(length=32),
            nullable=False,
            server_default="0.00",
        ),
    )
    op.add_column(
        "contracts",
        sa.Column("last_payment_at", sa.String(length=32), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("contracts", "last_payment_at")
    op.drop_column("contracts", "unpaid_interest")
    op.drop_column("contracts", "remaining_principal")
