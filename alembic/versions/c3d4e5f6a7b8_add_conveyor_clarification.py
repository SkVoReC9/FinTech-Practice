"""add conveyor and clarification fields

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-08-29 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("applications", sa.Column("stage_due_at", sa.String(length=64), nullable=True))
    op.add_column(
        "applications", sa.Column("clarification_type", sa.String(length=32), nullable=True)
    )
    op.add_column("applications", sa.Column("clarification_message", sa.Text(), nullable=True))
    op.add_column(
        "applications",
        sa.Column("clarification_satisfied", sa.Boolean(), nullable=False, server_default="0"),
    )
    op.add_column(
        "applications",
        sa.Column("clarification_monthly_payments", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "applications",
        sa.Column("clarification_obligations_count", sa.Integer(), nullable=True),
    )
    op.add_column("applications", sa.Column("created_at", sa.String(length=64), nullable=True))

    op.create_table(
        "application_status_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("application_id", sa.String(length=36), nullable=False),
        sa.Column("from_status", sa.String(length=32), nullable=True),
        sa.Column("to_status", sa.String(length=32), nullable=False),
        sa.Column("at", sa.String(length=64), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_application_status_events_application_id",
        "application_status_events",
        ["application_id"],
    )

    op.create_table(
        "application_clarification_files",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("application_id", sa.String(length=36), nullable=False),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("original_name", sa.String(length=256), nullable=False),
        sa.Column("stored_path", sa.String(length=512), nullable=False),
        sa.Column("content_type", sa.String(length=128), nullable=True),
        sa.Column("uploaded_at", sa.String(length=64), nullable=False),
        sa.ForeignKeyConstraint(["application_id"], ["applications.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_application_clarification_files_application_id",
        "application_clarification_files",
        ["application_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_application_clarification_files_application_id",
        table_name="application_clarification_files",
    )
    op.drop_table("application_clarification_files")
    op.drop_index(
        "ix_application_status_events_application_id",
        table_name="application_status_events",
    )
    op.drop_table("application_status_events")
    op.drop_column("applications", "created_at")
    op.drop_column("applications", "clarification_obligations_count")
    op.drop_column("applications", "clarification_monthly_payments")
    op.drop_column("applications", "clarification_satisfied")
    op.drop_column("applications", "clarification_message")
    op.drop_column("applications", "clarification_type")
    op.drop_column("applications", "stage_due_at")
