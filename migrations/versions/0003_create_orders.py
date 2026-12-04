"""Create orders and their purchase-price snapshots."""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE commercecore.orders (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            customer_id bigint NOT NULL
                REFERENCES commercecore.users (id) ON DELETE RESTRICT,
            checkout_key text NOT NULL,
            status text NOT NULL DEFAULT 'pending',
            created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
            finalized_at timestamptz,
            UNIQUE (customer_id, checkout_key),
            CONSTRAINT ck_orders_checkout_key_nonblank
                CHECK (checkout_key ~ '[^[:space:]]'),
            CONSTRAINT ck_orders_status
                CHECK (status IN ('pending', 'confirmed', 'cancelled', 'expired')),
            CONSTRAINT ck_orders_finalization
                CHECK ((status = 'pending') = (finalized_at IS NULL))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE commercecore.order_items (
            order_id bigint NOT NULL
                REFERENCES commercecore.orders (id) ON DELETE RESTRICT,
            product_id bigint NOT NULL
                REFERENCES commercecore.products (id) ON DELETE RESTRICT,
            quantity integer NOT NULL CHECK (quantity > 0),
            unit_purchase_price numeric(12,2) NOT NULL,
            PRIMARY KEY (order_id, product_id),
            CONSTRAINT ck_order_items_price_valid
                CHECK (
                    unit_purchase_price >= 0
                    AND unit_purchase_price < 'NaN'::numeric
                )
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE commercecore.order_items")
    op.execute("DROP TABLE commercecore.orders")
