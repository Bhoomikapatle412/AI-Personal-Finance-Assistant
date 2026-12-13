"""Add OTHER to the shared PostgreSQL paymentmethod enum.

Revision ID: a1b2c3d4e5f6
Revises: 9f2c8e4a1d70
Create Date: 2026-12-13
"""

from alembic import op


revision = "a1b2c3d4e5f6"
down_revision = "9f2c8e4a1d70"
branch_labels = None
depends_on = None


def upgrade():
    # The original ledger migration created paymentmethod without OTHER.
    # Later tables refer to that same named PostgreSQL enum, so add the value
    # here to make the final schema match models.enums.PaymentMethod.
    if op.get_bind().dialect.name == "postgresql":
        op.execute("ALTER TYPE paymentmethod ADD VALUE IF NOT EXISTS 'OTHER'")


def downgrade():
    # PostgreSQL enum labels cannot be safely removed without rebuilding the
    # type and every dependent column. Keep the value on downgrade.
    pass
