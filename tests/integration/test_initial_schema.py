"""Rehearse the Phase 4 migrations on isolated PostgreSQL."""

import os

import pytest
from sqlalchemy import URL, create_engine, inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.pool import NullPool


@pytest.mark.skipif(
    os.getenv("COMMERCECORE_RUN_MIGRATION_TESTS") != "1",
    reason="requires the local PostgreSQL test administrator and migration tools",
)
def test_phase_four_schema() -> None:
    from alembic import command
    from alembic.config import Config

    url = URL.create(
        "postgresql+psycopg",
        username="commercecore_test_admin",
        password=os.environ["COMMERCECORE_TEST_POSTGRES_PASSWORD"],
        host="127.0.0.1",
        port=int(os.getenv("COMMERCECORE_TEST_POSTGRES_PORT", "15433")),
        database="commercecore_test",
        query={"connect_timeout": "5"},
    )
    engine = create_engine(url, poolclass=NullPool)

    with engine.connect() as connection:
        connection.begin()
        identity = connection.exec_driver_sql(
            "SELECT current_database(), current_user"
        ).one()
        assert tuple(identity) == ("commercecore_test", "commercecore_test_admin")

        # An existing schema must be preserved. CREATE will fail if one exists.
        connection.exec_driver_sql("CREATE SCHEMA commercecore")
        config = Config("alembic.ini")
        config.attributes["connection"] = connection
        command.upgrade(config, "0005")

        revision = connection.exec_driver_sql(
            "SELECT version_num FROM commercecore.alembic_version"
        ).scalar_one()
        assert revision == "0005"
        assert set(inspect(connection).get_table_names(schema="commercecore")) == {
            "alembic_version",
            "categories",
            "products",
            "inventory_balances",
            "users",
            "carts",
            "cart_items",
            "orders",
            "order_items",
            "inventory_reservations",
            "inventory_movements",
        }

        # A whitespace-only category must violate its named CHECK constraint.
        with pytest.raises(IntegrityError) as blank_name, connection.begin_nested():
            connection.exec_driver_sql(
                "INSERT INTO commercecore.categories (name) VALUES ('   ')"
            )
        assert blank_name.value.orig.sqlstate == "23514"
        assert (
            blank_name.value.orig.diag.constraint_name == "ck_categories_name_nonblank"
        )

        # An order must reference an existing customer.
        with (
            pytest.raises(IntegrityError) as missing_customer,
            connection.begin_nested(),
        ):
            connection.exec_driver_sql(
                """
                INSERT INTO commercecore.orders (customer_id, checkout_key)
                VALUES (999, 'missing-customer')
                """
            )
        assert missing_customer.value.orig.sqlstate == "23503"

        connection.rollback()
