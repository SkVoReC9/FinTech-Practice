import os
from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./fintech_practice.db")

_connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    _connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=_connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


if DATABASE_URL.startswith("sqlite"):

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def run_migrations() -> None:
    from alembic import command
    from alembic.config import Config

    cfg = Config("alembic.ini")
    cfg.set_main_option("sqlalchemy.url", DATABASE_URL)
    command.upgrade(cfg, "head")


def init_db() -> None:
    """Apply Alembic migrations (preferred) or create_all fallback."""
    alembic_ini = os.path.join(os.getcwd(), "alembic.ini")
    if os.path.isfile(alembic_ini):
        run_migrations()
        return

    from src.application import models as application_models  # noqa: F401
    from src.client import models as client_models  # noqa: F401
    from src.contract import models as contract_models  # noqa: F401
    from src.payment import models as payment_models  # noqa: F401
    from src.product import models as product_models  # noqa: F401
    from src.schedule import models as schedule_models  # noqa: F401
    from src.user import models as user_models  # noqa: F401

    Base.metadata.create_all(bind=engine)
