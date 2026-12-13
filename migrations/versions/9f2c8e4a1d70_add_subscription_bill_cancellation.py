"""add cancellation tracking to subscription bills

Revision ID: 9f2c8e4a1d70
Revises: ec726addbffa
Create Date: 2026-12-13
"""

from alembic import op
import sqlalchemy as sa


revision = "9f2c8e4a1d70"
down_revision = "ec726addbffa"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "subscription_bills",
        sa.Column("cancelled_at", sa.DateTime(), nullable=True)
    )


def downgrade():
    op.drop_column("subscription_bills", "cancelled_at")
