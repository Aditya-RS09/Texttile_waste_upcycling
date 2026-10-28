"""Matched for you + feedback + "new lot matches you" notifications.

Kalaa Bags: interests cotton/canvas/denim/medium weight, Bag maker, Karnataka.
Tiny Threads: interests jersey/fleece/soft, Toy maker, Maharashtra.
Live lots: 1041 cotton (bag/toy makers, Tamil Nadu), 1018 poly-cotton (bag makers),
1007 nylon (bag makers), 998 polyester fleece (toy makers)."""

from tests.conftest import BUYER as NEW_BUYER, auth_header, image_bytes, signup

KALAA, TINY, SELLER = "buyer@reweave.in", "tinythreads@reweave.in", "factory@reweave.in"


def _matched(client, token):
    res = client.get("/api/listings/matched", headers=auth_header(token))
    assert res.status_code == 200, res.text
    return res.json()


def test_matches_are_scored_with_reasons(client, seeded):
    page = _matched(client, seeded[KALAA])
    assert page["fallback"] is False and page["basedOn"] == ["cotton", "canvas", "denim", "medium weight"]
    got = [(i["id"], i["matchScore"], i["matchReasons"]) for i in page["items"]]
    assert got == [
        (1041, 0.4, ["cotton", "bag makers"]),   # 0.6 x 1/4 interests + 0.25 business type
        (1018, 0.25, ["bag makers"]),
        (1007, 0.25, ["bag makers"]),            # equal scores: newest first
    ]                                            # 998 (toy makers, polyester) doesn't match at all

    tiny = [(i["id"], i["matchReasons"]) for i in _matched(client, seeded[TINY])["items"]]
    assert tiny == [(998, ["fleece", "soft", "toy makers"]), (1041, ["toy makers"])]


def test_no_match_falls_back_to_newest(client, seeded):
    token = signup(client, {**NEW_BUYER, "businessType": "Other"})["token"]
    page = _matched(client, token)
    assert page["fallback"] is True and page["basedOn"] == []
    assert [i["id"] for i in page["items"]] == [1041, 1018, 1007, 998]


def test_feedback_drives_match_accuracy(client, seeded):
    rate = lambda lot, useful: client.post(f"/api/listings/{lot}/match-feedback", json={"useful": useful},
                                           headers=auth_header(seeded[KALAA])).json()
    assert rate(1041, True) == {"useful": True, "matchAccuracy": 100}
    assert rate(1018, False) == {"useful": False, "matchAccuracy": 50}
    assert rate(1018, True)["matchAccuracy"] == 100                      # changing your mind overwrites

    items = {i["id"]: i["myFeedback"] for i in _matched(client, seeded[KALAA])["items"]}
    assert items == {1041: True, 1018: True, 1007: None}
    summary = client.get("/api/buyer/summary", headers=auth_header(seeded[KALAA])).json()
    assert (summary["matchAccuracy"], summary["matchRatings"]) == (100, 2)

    assert client.post("/api/listings/1041/match-feedback", json={"useful": True},
                       headers=auth_header(seeded[SELLER])).status_code == 403
    assert client.post("/api/listings/99999/match-feedback", json={"useful": True},
                       headers=auth_header(seeded[KALAA])).status_code == 404


def _publish(client, seeded, upload_dir, **overrides):
    photo = client.post("/api/uploads/photo", files={"file": ("p.png", image_bytes(), "image/png")},
                        headers=auth_header(seeded[SELLER])).json()["photoUrl"]
    body = {"title": "Natural canvas off-cuts", "description": "Heavy natural cotton canvas, large pieces.",
            "fibre": "Cotton", "weightKg": 20, "pricePerKg": 200, "photoUrl": photo,
            "tags": ["canvas", "cotton", "natural"], "bestBuyers": ["bag makers"], **overrides}
    res = client.post("/api/listings", json=body, headers=auth_header(seeded[SELLER]))
    assert res.status_code == 201, res.text
    return res.json()


def _match_alerts(client, token):
    items = client.get("/api/notifications", params={"unreadOnly": True}, headers=auth_header(token)).json()["items"]
    return [n for n in items if n["text"].startswith("New lot matches you")]


def test_matching_buyers_hear_about_new_lots(client, seeded, upload_dir):
    lot = _publish(client, seeded, upload_dir)
    alerts = _match_alerts(client, seeded[KALAA])                        # 0.6 x 2/4 + 0.25 = 0.55
    assert len(alerts) == 1 and alerts[0]["meta"] == f"{lot['code']} · canvas, cotton, bag makers"
    assert _match_alerts(client, seeded[TINY]) == []                     # nothing in common


def test_drafts_notify_only_when_published(client, seeded, upload_dir):
    lot = _publish(client, seeded, upload_dir, status="draft")
    assert _match_alerts(client, seeded[KALAA]) == []
    client.patch(f"/api/listings/{lot['id']}", json={"status": "live"}, headers=auth_header(seeded[SELLER]))
    assert len(_match_alerts(client, seeded[KALAA])) == 1
