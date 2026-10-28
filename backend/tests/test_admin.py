from tests.conftest import SELLER as NEW_SELLER, auth_header, signup

ADMIN, SELLER, BUYER = "admin@reweave.in", "factory@reweave.in", "buyer@reweave.in"


def _units(client, token, **params):
    return client.get("/api/admin/units", params=params, headers=auth_header(token))


def test_units_list_with_verification_info(client, seeded):
    units = _units(client, seeded[ADMIN]).json()
    assert {u["email"] for u in units} == {"factory@reweave.in", "shakti@reweave.in", "anand@reweave.in", "nova@reweave.in"}

    at = next(u for u in units if u["email"] == SELLER)
    assert (at["name"], at["gst"], at["verified"]) == ("AT Garments", "33AACCG1234F1Z5", True)
    assert (at["listings"], at["liveListings"], at["ordersSold"]) == (3, 1, 2)   # 1041 live; 2291 + 2287 sold
    assert at["readyToVerify"] is False                                          # no pickup address yet
    assert _units(client, seeded[ADMIN], verified=False).json() == []


def test_new_unit_shows_up_unverified_and_gets_verified(client, seeded):
    new_id = signup(client, NEW_SELLER)["user"]["id"]
    todo = _units(client, seeded[ADMIN], verified=False).json()
    assert [u["id"] for u in todo] == [new_id]

    res = client.patch(f"/api/admin/users/{new_id}/verify", json={"verified": True}, headers=auth_header(seeded[ADMIN]))
    assert res.status_code == 200 and res.json()["verified"] is True

    token = client.post("/api/auth/login", json={"email": NEW_SELLER["email"], "password": NEW_SELLER["password"]}).json()["token"]
    assert client.get("/api/auth/me", headers=auth_header(token)).json()["verified"] is True
    inbox = client.get("/api/notifications", headers=auth_header(token)).json()["items"]
    assert inbox[0]["text"] == "Your account is verified" and inbox[0]["tone"] == "ok"

    client.patch(f"/api/admin/users/{new_id}/verify", json={"verified": False}, headers=auth_header(seeded[ADMIN]))
    inbox = client.get("/api/notifications", headers=auth_header(token)).json()["items"]
    assert inbox[0]["text"] == "Your Verified badge was removed"


def test_admin_only(client, seeded):
    assert _units(client, seeded[SELLER]).status_code == 403
    assert client.patch("/api/admin/users/1/verify", json={"verified": True}, headers=auth_header(seeded[BUYER])).status_code == 403


def test_cant_verify_admins_or_missing_users(client, seeded):
    admin_id = client.get("/api/auth/me", headers=auth_header(seeded[ADMIN])).json()["id"]
    for user_id in (admin_id, 99999):
        res = client.patch(f"/api/admin/users/{user_id}/verify", json={"verified": True}, headers=auth_header(seeded[ADMIN]))
        assert res.status_code == 404
