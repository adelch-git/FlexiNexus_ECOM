"""
Alembic migration environment for FlexiNexus eBay Inventory Wrapper.

Reads DB URL from wrapper config and exposes models metadata.
"""
from __future__ import annotations

import os
from logging.config import fileConfig

from sqlalchemy import engine_from_config, pool
from alembic import context

# this is the Alembic Config object, which provides
# access to the values within the .ini file in use.
config = context.config

# Interpret the config file for Python logging.
# This line sets up loggers basically.
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import wrapper models and engine
from flexinexus.wrappers.ebay_inventory.models import Base  # noqa: E402
from flexinexus.wrappers.ebay_inventory.database import get_engine  # noqa: E402

# target metadata for 'autogenerate' support
target_metadata = Base.metadata


def get_url() -> str:
    # Prefer environment override; otherwise use wrapper config
    try:
        from flexinexus.wrappers.ebay_inventory.config import get_ebay_inventory_config
        cfg = get_ebay_inventory_config()
        return os.environ.get("EBAY_INVENTORY_DATABASE_URL", cfg.database_url)
    except Exception:
        # fallback for early bootstrap when settings are not importable
        env_url = os.environ.get("EBAY_INVENTORY_DATABASE_URL")
        if not env_url:
            raise
        return env_url


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    connectable = get_engine()

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()

