import logging
import os
from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from src.application import models as application_models  # noqa: F401
from src.client import models as client_models  # noqa: F401
from src.contract import models as contract_models  # noqa: F401
from src.payment import models as payment_models  # noqa: F401
from src.product import models as product_models  # noqa: F401
from src.schedule import models as schedule_models  # noqa: F401
from src.shared.db import DATABASE_URL, Base
from src.user import models as user_models  # noqa: F401

config = context.config

# Alembic's default fileConfig(disable_existing_loggers=True) wipes app handlers.
# Skip when FinTech logging is already configured (API lifespan → init_db → migrations).
if config.config_file_name is not None:
    fintech = logging.getLogger("fintech")
    if fintech.handlers:
        pass
    else:
        fileConfig(config.config_file_name, disable_existing_loggers=False)

config.set_main_option("sqlalchemy.url", os.getenv("DATABASE_URL", DATABASE_URL))
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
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
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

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
