"""Create users, customer carts, and cart items."""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        """
        CREATE TABLE commercecore.users (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            auth_subject text NOT NULL UNIQUE,
            role text NOT NULL,
            CONSTRAINT ck_users_subject_nonblank
                CHECK (auth_subject ~ '[^[:space:]]'),
            CONSTRAINT ck_users_role
                CHECK (role IN ('customer', 'administrator'))
        )
        """
    )
    op.execute(
        """
        CREATE TABLE commercecore.carts (
            id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
            customer_id bigint NOT NULL UNIQUE
                REFERENCES commercecore.users (id) ON DELETE RESTRICT
        )
        """
    )
    op.execute(
        """
        CREATE TABLE commercecore.cart_items (
            cart_id bigint NOT NULL
                REFERENCES commercecore.carts (id) ON DELETE CASCADE,
            product_id bigint NOT NULL
                REFERENCES commercecore.products (id) ON DELETE RESTRICT,
            quantity integer NOT NULL CHECK (quantity > 0),
            PRIMARY KEY (cart_id, product_id)
        )
        """
    )


def downgrade() -> None:
    op.execute("DROP TABLE commercecore.cart_items")
    op.execute("DROP TABLE commercecore.carts")
    op.execute("DROP TABLE commercecore.users")
