"""add_product_form_fields

Revision ID: a1b2c3d4e5f6
Revises: 6d453398f502
Create Date: 2026-08-25 22:58:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, Sequence[str], None] = '6d453398f502'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('applications', sa.Column('car_condition', sa.String(length=16), nullable=True))
    op.add_column('applications', sa.Column('insurance_osago', sa.Boolean(), nullable=True))
    op.add_column('applications', sa.Column('insurance_kasko', sa.Boolean(), nullable=True))
    op.add_column('applications', sa.Column('grace_period', sa.Boolean(), nullable=True))
    op.add_column('applications', sa.Column('property_amount', sa.String(length=32), nullable=True))
    op.add_column('applications', sa.Column('down_payment', sa.String(length=32), nullable=True))
    op.add_column('applications', sa.Column('property_kind', sa.String(length=16), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('applications', 'property_kind')
    op.drop_column('applications', 'down_payment')
    op.drop_column('applications', 'property_amount')
    op.drop_column('applications', 'grace_period')
    op.drop_column('applications', 'insurance_kasko')
    op.drop_column('applications', 'insurance_osago')
    op.drop_column('applications', 'car_condition')
