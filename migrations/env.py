"""Run CommerceCore schema migrations against PostgreSQL."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine
from sqlalchemy.engine import Connection
from sqlalchemy.pool import NullPool

from commercecore.settings import MigrationSettings

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def run_migrations_offline() -> None:
    """Generate PostgreSQL SQL for review without opening a connection."""
    context.configure(
        dialect_name="postgresql",
        literal_binds=True,
        version_table_schema="commercecore",
    )

    with context.begin_transaction():
        context.run_migrations()


def apply_migrations(connection: Connection) -> None:
    """Apply CommerceCore revisions on the supplied connection."""
    context.configure(connection=connection, version_table_schema="commercecore")

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Use the caller's connection or open one with migration credentials."""
    connection = config.attributes.get("connection")
    if connection is not None:
        apply_migrations(connection)
        return

    settings = MigrationSettings()
    engine = create_engine(
        settings.migration_database_url.get_secret_value(),
        poolclass=NullPool,
    )

    with engine.connect() as connection:
        apply_migrations(connection)


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
