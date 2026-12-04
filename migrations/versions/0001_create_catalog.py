"""Create catalog categories, products, and inventory balances."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE commercecore.categories (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            name text NOT NULL,
            CONSTRAINT ck_categories_name_nonblank
                CHECK (name ~ '[^[:space:]]')
        )
        """
    )
    op.execute(
        """
        CREATE TABLE commercecore.products (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            category_id bigint NOT NULL
                REFERENCES commercecore.categories (id) ON DELETE RESTRICT,
            name text NOT NULL,
            current_unit_price numeric(12,2) NOT NULL,
            CONSTRAINT ck_products_name_nonblank
                CHECK (name ~ '[^[:space:]]'),
            CONSTRAINT ck_products_price_valid
                CHECK (current_unit_price >= 0 AND current_unit_price < 'NaN'::numeric)
        )
        """
    )
    op.execute(
        """
        CREATE TABLE commercecore.inventory_balances (
            product_id bigint PRIMARY KEY
                REFERENCES commercecore.products (id) ON DELETE RESTRICT,
            available_quantity integer NOT NULL DEFAULT 0
                CHECK (available_quantity >= 0),
            reserved_quantity integer NOT NULL DEFAULT 0
                CHECK (reserved_quantity >= 0)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE commercecore.inventory_balances")
    op.execute("DROP TABLE commercecore.products")
    op.execute("DROP TABLE commercecore.categories")
