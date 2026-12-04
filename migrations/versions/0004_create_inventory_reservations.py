"""Create one inventory reservation per order."""

from alembic import op

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE commercecore.inventory_reservations (
            order_id bigint PRIMARY KEY
                REFERENCES commercecore.orders (id) ON DELETE RESTRICT,
            status text NOT NULL DEFAULT 'active',
            expires_at timestamptz NOT NULL,
            CONSTRAINT ck_inventory_reservations_status
                CHECK (status IN ('active', 'consumed', 'released'))
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE commercecore.inventory_reservations")
