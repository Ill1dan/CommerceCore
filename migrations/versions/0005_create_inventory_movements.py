"""Record administrative inventory adjustments."""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE commercecore.inventory_movements (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            product_id bigint NOT NULL
                REFERENCES commercecore.products (id) ON DELETE RESTRICT,
            administrator_id bigint NOT NULL
                REFERENCES commercecore.users (id) ON DELETE RESTRICT,
            quantity_delta integer NOT NULL CHECK (quantity_delta <> 0),
            reason text NOT NULL CHECK (reason ~ '[^[:space:]]'),
            recorded_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE commercecore.inventory_movements")
