"""Tests run against a throw-away in-memory SQLite database, so they need no MySQL.
Each test gets a fresh, empty schema."""

from io import BytesIO

import pytest
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registers all tables)
from app.core.config import settings
from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,  # one shared connection, so the in-memory DB survives
    )
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    session = TestingSession()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture
def client(db_session):
    app.dependency_overrides[get_db] = lambda: db_session
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def upload_dir(tmp_path, monkeypatch):
    """Photos written during a test go to a temp folder, not backend/uploads/."""
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path))
    return tmp_path


@pytest.fixture
def seeded(client, db_session):
    """The demo data from scripts/seed.py, plus a token for each demo account by email.

    Tokens are minted directly (login itself is covered in test_auth.py); going
    through /login would run bcrypt 8 times per test and make the suite slow."""
    from sqlalchemy import select

    from app.core.security import create_access_token
    from app.models import User
    from scripts.seed import seed

    seed(db_session)
    db_session.commit()
    return {
        u.email: create_access_token(u.id, u.role.value) for u in db_session.scalars(select(User))
    }


def image_bytes(fmt: str = "PNG", size=(1600, 1200), colour=(168, 196, 224)) -> bytes:
    buf = BytesIO()
    Image.new("RGB", size, colour).save(buf, fmt)
    return buf.getvalue()


SELLER = {
    "name": "Test Garments",
    "email": "seller@test.in",
    "password": "secret123",
    "role": "seller",
    "city": "Tiruppur",
    "phone": "98400 11223",
    "businessType": "Knitwear unit",
}
BUYER = {**SELLER, "name": "Test Bags", "email": "buyer@test.in", "role": "buyer", "businessType": "Bag maker"}


def signup(client, body) -> dict:
    res = client.post("/api/auth/signup", json=body)
    assert res.status_code == 201, res.text
    return res.json()


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
