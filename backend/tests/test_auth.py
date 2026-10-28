import jwt
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.core.config import settings
from app.core.deps import require_role
from app.db.session import get_db
from app.models import User, UserRole
from tests.conftest import BUYER, SELLER, auth_header, signup


def test_health(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_signup_returns_token_and_camelcase_user(client):
    data = signup(client, SELLER)
    user = data["user"]

    assert data["token"]
    assert user["role"] == "seller"
    assert user["businessType"] == "Knitwear unit"  # camelCase, like the React app expects
    assert user["joinedOn"]  # same field name as flow/src/data/users.js
    assert user["verified"] is False
    assert "password" not in str(user).lower()
    assert "createdAt" not in user


def test_signup_duplicate_email_is_case_insensitive(client):
    signup(client, SELLER)
    res = client.post("/api/auth/signup", json={**SELLER, "email": "SELLER@test.in"})
    assert res.status_code == 409
    assert res.json()["detail"] == "That email is already registered."


def test_signup_cannot_create_admin(client):
    res = client.post("/api/auth/signup", json={**SELLER, "role": "admin"})
    assert res.status_code == 422


def test_signup_validates_fields(client):
    assert client.post("/api/auth/signup", json={**SELLER, "password": "123"}).status_code == 422
    assert client.post("/api/auth/signup", json={**SELLER, "phone": "abc"}).status_code == 422
    assert client.post("/api/auth/signup", json={**SELLER, "email": "nope"}).status_code == 422


def test_signup_ignores_extra_form_fields(client):
    # the React form also sends `confirm` and `agree`
    res = client.post("/api/auth/signup", json={**BUYER, "confirm": "secret123", "agree": True})
    assert res.status_code == 201


def test_login_success(client):
    signup(client, SELLER)
    res = client.post("/api/auth/login", json={"email": "Seller@Test.in", "password": "secret123"})
    assert res.status_code == 200
    assert res.json()["user"]["email"] == "seller@test.in"


def test_login_wrong_password_and_unknown_email_look_the_same(client):
    signup(client, SELLER)
    wrong_pw = client.post("/api/auth/login", json={"email": "seller@test.in", "password": "nope99"})
    no_user = client.post("/api/auth/login", json={"email": "ghost@test.in", "password": "nope99"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json()


def test_me_needs_a_valid_token(client):
    token = signup(client, SELLER)["token"]

    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=auth_header(token + "x")).status_code == 401

    forged = jwt.encode({"sub": "1", "role": "admin"}, "an-attacker-secret-that-is-long-enough-1234", algorithm="HS256")
    assert client.get("/api/auth/me", headers=auth_header(forged)).status_code == 401

    res = client.get("/api/auth/me", headers=auth_header(token))
    assert res.status_code == 200
    assert res.json()["email"] == "seller@test.in"


def test_role_comes_from_database_not_token(client, db_session):
    data = signup(client, BUYER)
    # a token that *claims* seller, correctly signed, for a buyer account
    fake = jwt.encode(
        {"sub": str(data["user"]["id"]), "role": "seller"},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )
    guarded = _guarded_app(db_session)
    assert guarded.get("/seller-only", headers=auth_header(fake)).status_code == 403


def test_require_role(client, db_session):
    seller_token = signup(client, SELLER)["token"]
    buyer_token = signup(client, BUYER)["token"]
    guarded = _guarded_app(db_session)

    assert guarded.get("/seller-only", headers=auth_header(seller_token)).status_code == 200
    assert guarded.get("/seller-only", headers=auth_header(buyer_token)).status_code == 403
    assert guarded.get("/seller-only").status_code == 401


def _guarded_app(db_session) -> TestClient:
    """A tiny app with one seller-only route, to test the require_role dependency."""
    test_app = FastAPI()

    @test_app.get("/seller-only")
    def seller_only(user: User = Depends(require_role(UserRole.seller))):
        return {"name": user.name}

    test_app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(test_app)


def test_admin_reset_password_script(client, db_session):
    """scripts/reset_password.py: the old password stops working, the new one logs in."""
    import pytest as _pytest

    from scripts.reset_password import reset_password

    signup(client, {"name": "Reset Me", "email": "reset@example.in", "password": "oldpass1", "role": "buyer",
                    "city": "Pune", "phone": "9876543210", "businessType": "Toy maker"})
    temp = reset_password(db_session, "RESET@example.in")  # e-mail match ignores case
    assert len(temp) >= 12
    login = lambda pw: client.post("/api/auth/login", json={"email": "reset@example.in", "password": pw})  # noqa: E731
    assert login("oldpass1").status_code == 401
    assert login(temp).status_code == 200
    assert reset_password(db_session, "reset@example.in", "chosen123") == "chosen123"
    assert login("chosen123").status_code == 200
    with _pytest.raises(LookupError):
        reset_password(db_session, "nobody@example.in")
    with _pytest.raises(ValueError):
        reset_password(db_session, "reset@example.in", "123")
