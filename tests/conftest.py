import os
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

# Use in-memory DB before app imports bind to file DB heavily in tests via override.
os.environ.setdefault("TESTING", "1")

from src.main import app
from src.product.seed import seed_products
from src.shared.db import Base, get_db


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    # Register metadata
    from src.application import models as application_models  # noqa: F401
    from src.client import models as client_models  # noqa: F401
    from src.contract import models as contract_models  # noqa: F401
    from src.payment import models as payment_models  # noqa: F401
    from src.product import models as product_models  # noqa: F401
    from src.schedule import models as schedule_models  # noqa: F401
    from src.user import models as user_models  # noqa: F401

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    seed_products(session)
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db() -> Generator[Session, None, None]:
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
