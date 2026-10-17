"""Tests run against a throw-away in-memory SQLite database, so they need no MySQL.
Each test gets a fresh, empty schema."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401  (registers all tables)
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
