"""add_users_table

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-08-26 00:31:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b2c3d4e5f6a7'
down_revision: Union[str, Sequence[str], None] = 'a1b2c3d4e5f6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'users',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('email', sa.String(length=256), nullable=False),
        sa.Column('secret_code_hash', sa.String(length=128), nullable=False),
        sa.Column('full_name', sa.String(length=256), nullable=False),
        sa.Column('age', sa.Integer(), nullable=False),
        sa.Column('income', sa.String(length=32), nullable=False),
        sa.Column('obligations', sa.String(length=32), nullable=False),
        sa.Column('client_id', sa.String(length=36), nullable=False),
        sa.Column('created_at', sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(['client_id'], ['clients.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('client_id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('users')
