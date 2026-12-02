import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app import models  # noqa: F401
from app.main import app
from app.models import User
from app.security import hash_password

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestSession = sessionmaker(bind=engine, autoflush=False)


def _override_db():
    db = TestSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_db


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with TestSession() as s:
        s.add(User(email="admin@g23.test", password_hash=hash_password("adminpass1"), role="admin"))
        s.add(User(email="analyst@g23.test", password_hash=hash_password("analystpass1"), role="analyst"))
        s.commit()


@pytest.fixture
def db():
    with TestSession() as s:
        yield s


@pytest.fixture
def client():
    return TestClient(app)


def _login(client, email, password):
    r = client.post("/api/auth/login", data={"username": email, "password": password})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
def admin(client):
    return _login(client, "admin@g23.test", "adminpass1")


@pytest.fixture
def analyst(client):
    return _login(client, "analyst@g23.test", "analystpass1")
