"""Alembic environment; the URL comes from DATABASE_URL/.env at run time."""

from __future__ import annotations

import os
from logging.config import fileConfig

from alembic import context
from dotenv import load_dotenv
from sqlalchemy import engine_from_config, pool, text

from app.core.config import Settings
from ml.data_access import normalize_database_url

load_dotenv()

SCHEMA = "training"
config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

database_url = os.getenv("DATABASE_URL") or Settings().database_url
if not database_url:
    database_url = config.get_main_option("sqlalchemy.url")
if not database_url:
    raise RuntimeError("DATABASE_URL is not configured")
database_url = normalize_database_url(database_url)
config.set_main_option("sqlalchemy.url", database_url.replace("%", "%%"))

target_metadata = None


def _prepare_schema(connection) -> None:
    """Create the target schema and move the legacy version table once.

    Existing volumes created before the schema normalization have
    ``public.housing_training_data`` and ``public.alembic_version``. The data
    table is moved by revision 0002; the version table must move before Alembic
    configures its migration context, otherwise Alembic would think the
    database is at revision zero and try to recreate the table.
    """

    connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {SCHEMA}"))
    public_version = connection.execute(
        text("SELECT to_regclass('public.alembic_version')")
    ).scalar()
    training_version = connection.execute(
        text(f"SELECT to_regclass('{SCHEMA}.alembic_version')")
    ).scalar()
    if public_version and not training_version:
        connection.execute(
            text(f"ALTER TABLE public.alembic_version SET SCHEMA {SCHEMA}")
        )
    connection.commit()


def run_migrations_offline() -> None:
    context.configure(
        url=database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        version_table_schema=SCHEMA,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        _prepare_schema(connection)
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            version_table_schema=SCHEMA,
        )
        with context.begin_transaction():
            context.run_migrations()
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
