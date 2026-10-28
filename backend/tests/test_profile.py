"""PATCH /api/users/me and the profile score."""

from tests.conftest import auth_header

SELLER, BUYER, ADMIN = "factory@reweave.in", "buyer@reweave.in", "admin@reweave.in"


def _me(client, token):
    return client.get("/api/auth/me", headers=auth_header(token)).json()


def _patch(client, token, **body):
    return client.patch("/api/users/me", json=body, headers=auth_header(token))


def test_score_and_missing_fields(client, seeded):
    me = _me(client, seeded[SELLER])
    assert (me["profileScore"], me["profileMissing"]) == (88, ["Pickup address"])

    res = _patch(client, seeded[SELLER], pickupAddress="Plot 12, SIDCO Estate, Tiruppur")
    assert res.status_code == 200
    assert (res.json()["profileScore"], res.json()["profileMissing"]) == (100, [])
    assert res.json()["pickupAddress"] == "Plot 12, SIDCO Estate, Tiruppur"

    cleared = _patch(client, seeded[SELLER], contactPerson="  ").json()          # blank clears optional fields
    assert cleared["contactPerson"] is None and cleared["profileMissing"] == ["Contact person"]


def test_gst_is_validated_and_a_change_pauses_verification(client, seeded):
    assert _patch(client, seeded[SELLER], gst="12345").status_code == 422
    res = _patch(client, seeded[SELLER], gst="29abcde1234f1z5").json()            # lower case is fine
    assert res["gst"] == "29ABCDE1234F1Z5" and res["verified"] is False

    admin_inbox = client.get("/api/notifications", headers=auth_header(seeded[ADMIN])).json()["items"]
    assert admin_inbox[0]["text"] == "AT Garments changed their GST number"
    # same GST again changes nothing
    assert _patch(client, seeded[SELLER], gst="29ABCDE1234F1Z5").json()["verified"] is False


def test_role_specific_fields(client, seeded):
    assert _patch(client, seeded[BUYER], gst="33AACCG1234F1Z5").status_code == 422
    assert _patch(client, seeded[BUYER], pickupAddress="Somewhere").status_code == 422
    assert _patch(client, seeded[SELLER], interests=["cotton"]).status_code == 422

    res = _patch(client, seeded[BUYER], interests=[" Cotton ", "denim", "cotton", ""]).json()
    assert res["interests"] == ["cotton", "denim"]


def test_cant_blank_required_fields_or_change_identity(client, seeded):
    assert _patch(client, seeded[SELLER], name=None).status_code == 422
    assert _patch(client, seeded[SELLER], phone="abc").status_code == 422
    res = _patch(client, seeded[SELLER], state="Tamil Nadu", email="hacker@x.in", role="admin", verified=False).json()
    assert (res["email"], res["role"], res["verified"]) == (SELLER, "seller", True)   # extras ignored


def test_admin_profile_is_always_complete(client, seeded):
    assert _me(client, seeded[ADMIN])["profileScore"] == 100
