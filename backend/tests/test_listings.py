"""Listings API against the seed data.

After seeding, the live lots are 1041 (Cotton, Medium, B, ₹195, 12.5 kg), 1018 (Poly-cotton,
Light, C, ₹95, 15.6 kg), 1007 (Nylon, Light, B, ₹230, 6.8 kg) and 998 (Polyester, Medium, B,
₹150, 11.2 kg). 1024 is reserved; the other five are sold."""

import pytest

from tests.conftest import auth_header, image_bytes

SELLER = "factory@reweave.in"      # owns 1041, 1038, 1035
OTHER_SELLER = "shakti@reweave.in"  # owns 1029, 1018, 998
BUYER = "buyer@reweave.in"


def _ids(res):
    assert res.status_code == 200, res.text
    return [item["id"] for item in res.json()["items"]]


def _browse(client, token, **params):
    return client.get("/api/listings", params=params, headers=auth_header(token))


@pytest.fixture
def new_listing(client, seeded, upload_dir):
    """Uploads a photo as the demo seller and returns a valid create body."""
    photo = client.post(
        "/api/uploads/photo",
        files={"file": ("p.png", image_bytes(), "image/png")},
        headers=auth_header(seeded[SELLER]),
    ).json()
    return {
        "title": "Teal cotton voile off-cuts",
        "description": "Light teal cotton voile left from a kurta run, soft and clean.",
        "fibre": "Cotton",
        "weave": "Voile",
        "colour": "Teal",
        "swatch": photo["swatch"],
        "weightKg": 7.5,
        "weightClass": "Light",
        "gsm": 80,
        "qualityGrade": "A",
        "qualityNote": "Clean, long pieces",
        "pricePerKg": 210,
        "priceRange": [190, 230],
        "tags": ["Cotton", "voile", "teal", "cotton"],
        "goodFor": ["pouches", "scarves"],
        "bestBuyers": ["bag makers"],
        "photoUrl": photo["photoUrl"],
    }


# ------------------------------------------------------------------ browse

def test_browse_shows_only_live_lots_in_frontend_shape(client, seeded):
    res = _browse(client, seeded[BUYER])
    assert sorted(_ids(res)) == [998, 1007, 1018, 1041]

    lot = next(i for i in res.json()["items"] if i["id"] == 1041)
    assert lot["code"] == "L-1041"
    assert lot["pricePerKg"] == 195 and lot["priceRange"] == [180, 210]
    assert lot["totalPrice"] == 2437.5  # 12.5 kg × ₹195
    assert lot["factory"]["name"] == "AT Garments"
    assert lot["postedOn"] == "2026-08-28"
    assert lot["isMine"] is False and lot["isSaved"] is False


def test_browse_filters(client, seeded):
    token = seeded[BUYER]
    assert _ids(_browse(client, token, fibre="cotton")) == [1041]
    assert sorted(_ids(_browse(client, token, weightClass="Light"))) == [1007, 1018]
    assert _ids(_browse(client, token, grade="C")) == [1018]
    assert _ids(_browse(client, token, weightClass="Light", grade="B")) == [1007]


def test_browse_search_matches_every_word(client, seeded):
    token = seeded[BUYER]
    assert _ids(_browse(client, token, q="fleece")) == [998]
    assert _ids(_browse(client, token, q="charcoal lining")) == [1018]
    assert _ids(_browse(client, token, q="waterproof")) == [1007]  # only in tags
    assert _ids(_browse(client, token, q="100%_cotton")) == []      # wildcards are literal


def test_browse_sorts(client, seeded):
    token = seeded[BUYER]
    assert _ids(_browse(client, token)) == [1041, 1018, 1007, 998]  # newest first
    assert _ids(_browse(client, token, sort="price_asc")) == [1018, 998, 1041, 1007]
    assert _ids(_browse(client, token, sort="price_desc")) == [1007, 1041, 998, 1018]
    assert _ids(_browse(client, token, sort="heaviest")) == [1018, 1041, 998, 1007]


def test_browse_paginates(client, seeded):
    first = _browse(client, seeded[BUYER], pageSize=3).json()
    second = _browse(client, seeded[BUYER], pageSize=3, page=2).json()
    assert (first["total"], first["pages"], len(first["items"])) == (4, 2, 3)
    assert len(second["items"]) == 1
    assert _browse(client, seeded[BUYER], pageSize=100).status_code == 422


def test_browse_needs_login(client, seeded):
    assert client.get("/api/listings").status_code == 401


# ------------------------------------------------------------------ detail

def test_detail_counts_views_from_others_only(client, seeded):
    before = client.get("/api/listings/1041", headers=auth_header(seeded[SELLER])).json()["views"]
    client.get("/api/listings/1041", headers=auth_header(seeded[BUYER]))
    after = client.get("/api/listings/1041", headers=auth_header(seeded[BUYER])).json()["views"]
    assert before == 142 and after == 144


def test_detail_visibility(client, seeded):
    buyer = auth_header(seeded[BUYER])
    assert client.get("/api/listings/1024", headers=buyer).json()["status"] == "reserved"
    assert client.get("/api/listings/1038", headers=buyer).json()["status"] == "sold"
    assert client.get("/api/listings/99999", headers=buyer).status_code == 404


# ------------------------------------------------------------------ create

def test_seller_publishes_a_lot(client, seeded, new_listing):
    res = client.post("/api/listings", json=new_listing, headers=auth_header(seeded[SELLER]))
    assert res.status_code == 201, res.text
    lot = res.json()

    assert lot["status"] == "live" and lot["isMine"] is True
    assert lot["tags"] == ["cotton", "voile", "teal"]  # cleaned and de-duplicated
    assert lot["photoUrl"] == new_listing["photoUrl"]
    assert lot["thumbUrl"].endswith("_thumb.jpg")
    assert lot["id"] in _ids(_browse(client, seeded[BUYER], q="voile"))


def test_create_rules(client, seeded, new_listing):
    assert client.post("/api/listings", json=new_listing, headers=auth_header(seeded[BUYER])).status_code == 403

    for bad_url in ("https://example.com/x.jpg", "/uploads/" + "a" * 32 + ".jpg", "/etc/passwd"):
        res = client.post("/api/listings", json={**new_listing, "photoUrl": bad_url}, headers=auth_header(seeded[SELLER]))
        assert res.status_code == 422, bad_url

    for bad in ({"weightKg": 0}, {"pricePerKg": -5}, {"priceRange": [300, 200]}, {"title": "x"}):
        res = client.post("/api/listings", json={**new_listing, **bad}, headers=auth_header(seeded[SELLER]))
        assert res.status_code == 422, bad


def test_draft_is_private_to_its_owner(client, seeded, new_listing):
    draft = client.post(
        "/api/listings", json={**new_listing, "status": "draft"}, headers=auth_header(seeded[SELLER])
    ).json()
    assert draft["id"] not in _ids(_browse(client, seeded[BUYER]))
    assert client.get(f"/api/listings/{draft['id']}", headers=auth_header(seeded[BUYER])).status_code == 404
    assert client.get(f"/api/listings/{draft['id']}", headers=auth_header(seeded[SELLER])).status_code == 200


# ------------------------------------------------------------------ edit / withdraw

def test_owner_edits_a_live_lot(client, seeded):
    res = client.patch("/api/listings/1041", json={"pricePerKg": 205.5, "tags": ["Poplin"]}, headers=auth_header(seeded[SELLER]))
    assert res.status_code == 200, res.text
    assert res.json()["pricePerKg"] == 205.5 and res.json()["tags"] == ["poplin"]


def test_edit_rules(client, seeded):
    seller = auth_header(seeded[SELLER])
    assert client.patch("/api/listings/1018", json={"pricePerKg": 1}, headers=auth_header(seeded[SELLER])).status_code == 403
    assert client.patch("/api/listings/1038", json={"pricePerKg": 1}, headers=seller).status_code == 409  # sold
    assert client.patch("/api/listings/1041", json={"title": None}, headers=seller).status_code == 422
    assert client.patch("/api/listings/1041", json={}, headers=seller).status_code == 422


def test_replacing_photo_is_retryable_and_visible_to_buyers(client, seeded, new_listing, db_session):
    from sqlalchemy import select

    from app.models import ListingPhoto

    seller = auth_header(seeded[SELLER])
    buyer = auth_header(seeded[BUYER])
    listing = client.post("/api/listings", json=new_listing, headers=seller).json()
    path = f"/api/listings/{listing['id']}"
    replacement = client.post("/api/uploads/photo", headers=seller, files={
        "file": ("replacement.png", image_bytes(colour=(195, 80, 70)), "image/png"),
    }).json()
    change = {key: replacement[key] for key in ("photoUrl", "swatch")}

    bad = client.patch(path, json={**change, "photoUrl": "/uploads/missing.jpg"}, headers=seller)
    assert bad.status_code == 422
    assert client.get(path, headers=buyer).json()["photoUrl"] == listing["photoUrl"]

    for _ in range(2):
        saved = client.patch(path, json=change, headers=seller)
        assert saved.status_code == 200, saved.text
        assert saved.json()["photoUrl"] == replacement["photoUrl"]
    loaded = client.get(path, headers=buyer).json()
    assert (loaded["photoUrl"], loaded["thumbUrl"], loaded["swatch"]) == (
        replacement["photoUrl"], replacement["thumbUrl"], replacement["swatch"]
    )
    photos = db_session.scalars(select(ListingPhoto).where(ListingPhoto.listing_id == listing["id"])).all()
    assert len(photos) == 2
    assert [photo.url for photo in photos if photo.is_primary] == [replacement["photoUrl"]]
    assert client.patch("/api/listings/1018", json=change, headers=seller).status_code == 403
    assert client.patch("/api/listings/1038", json=change, headers=seller).status_code == 409


def test_withdraw(client, seeded):
    seller = auth_header(seeded[SELLER])
    res = client.delete("/api/listings/1041", headers=seller)
    assert res.status_code == 200 and res.json()["status"] == "withdrawn"
    assert client.delete("/api/listings/1041", headers=seller).status_code == 200  # idempotent
    assert 1041 not in _ids(_browse(client, seeded[BUYER]))
    assert client.delete("/api/listings/1038", headers=seller).status_code == 409  # sold
    assert client.delete("/api/listings/1018", headers=seller).status_code == 403  # not mine


def test_my_listings(client, seeded):
    seller = auth_header(seeded[SELLER])
    assert sorted(_ids(client.get("/api/listings/mine", headers=seller))) == [1035, 1038, 1041]
    assert _ids(client.get("/api/listings/mine", params={"status": "live"}, headers=seller)) == [1041]
    assert client.get("/api/listings/mine", headers=auth_header(seeded[BUYER])).status_code == 403


def test_my_listings_search(client, seeded):
    """The seller's top-bar search: same every-word matching as browse, own lots only, any status."""
    seller = auth_header(seeded[SELLER])
    mine = lambda q: _ids(client.get("/api/listings/mine", params={"q": q}, headers=seller))  # noqa: E731
    assert mine("denim") == [1038]                       # sold lots are still found
    assert mine("cotton poplin") == [1041]               # both words must match
    assert mine("jersey  TRIMS") == [1035]               # case and extra spaces don't matter
    assert mine("silk") == []                            # another seller's fibre, not mine


# ------------------------------------------------------------------ saves

def test_save_is_idempotent_and_reversible(client, seeded):
    buyer = auth_header(seeded[BUYER])
    first = client.post("/api/listings/1041/save", headers=buyer).json()
    second = client.post("/api/listings/1041/save", headers=buyer).json()
    assert first == second == {"saved": True, "saves": 20}  # seed had 19

    lot = next(i for i in _browse(client, seeded[BUYER]).json()["items"] if i["id"] == 1041)
    assert lot["isSaved"] is True
    assert _ids(client.get("/api/saved", headers=buyer)) == [1041]

    assert client.delete("/api/listings/1041/save", headers=buyer).json() == {"saved": False, "saves": 19}
    assert client.delete("/api/listings/1041/save", headers=buyer).json() == {"saved": False, "saves": 19}
    assert _ids(client.get("/api/saved", headers=buyer)) == []


def test_only_buyers_save(client, seeded):
    assert client.post("/api/listings/1041/save", headers=auth_header(seeded[SELLER])).status_code == 403
