"""Le statut PENDING_PAYMENT devient AWAITING_PAYMENT.

Revision ID: 0003
Revises: 0002
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE orders SET status = 'AWAITING_PAYMENT' WHERE status = 'PENDING_PAYMENT'")
