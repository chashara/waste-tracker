import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import models
from app.auth import require_admin
from app.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine, autoflush=False, autocommit=False)()

    session.add_all(
        [
            models.Restaurant(id=1, name="Test Restaurant"),
            models.Restaurant(id=2, name="Second Restaurant"),
            models.Ingredient(id=1, name="Salmon", category="Fish", price_per_kg=18.0, grams_per_piece=None),
            models.Ingredient(id=2, name="Eggs", category="Dairy", price_per_kg=4.0, grams_per_piece=60),
        ]
    )
    session.commit()

    yield session

    session.close()
    engine.dispose()


def _override_db(db_session):
    def override_get_db():
        yield db_session

    return override_get_db


@pytest.fixture()
def raw_client(db_session):
    """A client with no shortcuts: admin endpoints really check the login."""
    app.dependency_overrides[get_db] = _override_db(db_session)
    # No "with" block: that would run the startup code against the real database
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture()
def client(db_session):
    """A client that is already logged in as admin, for tests that aren't about login."""
    app.dependency_overrides[get_db] = _override_db(db_session)
    app.dependency_overrides[require_admin] = lambda: None
    yield TestClient(app)
    app.dependency_overrides.clear()