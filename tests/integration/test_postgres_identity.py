import os

import psycopg
import pytest


@pytest.mark.skipif(
    os.getenv("COMMERCECORE_RUN_LOCAL_DB_TESTS") != "1",
    reason="requires the local PostgreSQL test service",
)
def test_local_database_identity() -> None:
    try:
        connection = psycopg.connect(
            host="127.0.0.1",
            port=int(os.getenv("COMMERCECORE_TEST_POSTGRES_PORT", "15433")),
            dbname="commercecore_test",
            user="commercecore_test_app",
            password=os.environ["COMMERCECORE_TEST_APP_PASSWORD"],
            connect_timeout=5,
        )
    except psycopg.OperationalError as exc:
        raise AssertionError(
            f"Test database connection failed ({type(exc).__name__}). "
            "Check the test service, published port, and test application credential."
        ) from None

    with connection:
        identity = connection.execute(
            """
            SELECT current_database(), current_user, system_user,
                   rolcanlogin, rolsuper, rolcreatedb, rolcreaterole,
                   rolreplication, rolbypassrls
            FROM pg_roles
            WHERE rolname = current_user
            """
        ).fetchone()

    assert identity == (
        "commercecore_test",
        "commercecore_test_app",
        "scram-sha-256:commercecore_test_app",
        True,
        False,
        False,
        False,
        False,
        False,
    )
