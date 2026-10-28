"""POST /api/ai/describe and the ai_kept bookkeeping on publish.

The OpenAI call is replaced by a fake (ai_service._call_openai), so these tests
never touch the network and cost nothing."""

import pytest
from sqlalchemy import select

from app.core.config import settings
from app.models import Listing
from app.services import ai_service
from app.services.ai_service import NOTICE_FAILED, NOTICE_NO_KEY, NOTICE_PRICE, AIListingDraft
from tests.conftest import auth_header, image_bytes

SELLER = "factory@reweave.in"
OTHER_SELLER = "shakti@reweave.in"
BUYER = "buyer@reweave.in"

# what the listing form sends to /describe
BASICS = {"weightKg": 7.5, "fibre": "Cotton", "colour": "Teal"}
# fields of a draft that the publish request accepts
DRAFT_FIELDS = (
    "title", "description", "fibre", "weave", "colour", "weightKg", "weightClass", "gsm",
    "qualityGrade", "qualityNote", "tags", "goodFor", "bestBuyers", "pricePerKg", "priceRange",
)


def _upload(client, token):
    res = client.post("/api/uploads/photo", files={"file": ("p.png", image_bytes(), "image/png")},
                      headers=auth_header(token))
    return res.json()["photoUrl"]


@pytest.fixture
def photo(client, seeded, upload_dir):
    return _upload(client, seeded[SELLER])


@pytest.fixture
def no_key(monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", None)


@pytest.fixture
def fake_ai(monkeypatch):
    """Turns the AI 'on' and lets each test decide what the model returns."""
    monkeypatch.setattr(settings, "openai_api_key", "test-key")
    calls = []

    def install(result):
        def fake(image_jpeg, seller_text):
            calls.append((image_jpeg, seller_text))
            if isinstance(result, Exception):
                raise result
            return result
        monkeypatch.setattr(ai_service, "_call_openai", fake)
        return calls

    return install


def _ai_draft(**overrides):
    base = dict(
        title="  Teal cotton voile off-cuts ", description="Soft teal voile in long clean strips.",
        weave="Voile", colour="teal blue", weight_class="Light", gsm_estimate=80,
        quality_grade="A", quality_note="Clean, long pieces",
        tags=["Cotton", "voile", "teal", "cotton", "light", "summer", "extra"],
        good_for=["scarves", "pouches", "linings", "quilts", "too many"],
        best_buyers=["bag makers", "artisans"],
        price_per_kg_inr=210, price_low_inr=200, price_high_inr=230,
    )
    return AIListingDraft(**{**base, **overrides})


def _describe(client, token, photo_url, **extra):
    return client.post("/api/ai/describe", json={**BASICS, "photoUrl": photo_url, **extra},
                       headers=auth_header(token))


# ------------------------------------------------------------------ describe

def test_no_key_gives_rule_based_draft(client, seeded, photo, no_key):
    res = _describe(client, seeded[SELLER], photo)
    assert res.status_code == 200, res.text
    d = res.json()

    assert (d["source"], d["notice"]) == ("fallback", NOTICE_NO_KEY)
    assert d["title"] == "Teal cotton off-cuts"
    assert "7.5 kg" in d["description"]
    assert (d["qualityGrade"], d["weightClass"]) == ("B", "Medium")
    assert (d["pricePerKg"], d["priceRange"]) == (195, [180, 210])
    assert d["draftToken"]


def test_ai_draft_is_tidied_and_seller_facts_win(client, seeded, photo, fake_ai):
    calls = fake_ai(_ai_draft())
    d = _describe(client, seeded[SELLER], photo).json()

    image, text = calls[0]
    assert image[:2] == b"\xff\xd8"           # the stored 1024 px JPEG was sent
    assert "Rs 195 per kg" in text and "7.5 kg" in text

    assert (d["source"], d["notice"], d["priceAdjusted"]) == ("ai", None, False)
    assert d["title"] == "Teal cotton voile off-cuts"
    assert (d["fibre"], d["colour"]) == ("Cotton", "Teal")  # typed by the seller, not the model's "teal blue"
    assert d["tags"] == ["cotton", "voile", "teal", "light", "summer", "extra"]  # lower-cased, de-duplicated, max 6
    assert len(d["goodFor"]) == 4
    assert (d["pricePerKg"], d["priceRange"], d["gsm"]) == (210, [200, 230], 80)


def test_ai_price_out_of_band_is_clamped(client, seeded, photo, fake_ai):
    fake_ai(_ai_draft(price_per_kg_inr=5000, price_low_inr=4800, price_high_inr=5200))
    d = _describe(client, seeded[SELLER], photo).json()
    assert (d["pricePerKg"], d["priceRange"]) == (390, [360, 420])
    assert (d["priceAdjusted"], d["notice"]) == (True, NOTICE_PRICE)


@pytest.mark.parametrize("result", [TimeoutError("took too long"), None])
def test_ai_error_or_refusal_falls_back(client, seeded, photo, fake_ai, result):
    fake_ai(result)
    d = _describe(client, seeded[SELLER], photo).json()
    assert (d["source"], d["notice"]) == ("fallback", NOTICE_FAILED)


def test_describe_rules(client, seeded, photo, no_key):
    assert _describe(client, seeded[BUYER], photo).status_code == 403
    assert _describe(client, seeded[SELLER], "/uploads/" + "0" * 32 + ".jpg").status_code == 422
    assert _describe(client, seeded[SELLER], photo, weightKg=0).status_code == 422


def test_real_sdk_request_and_parsing(monkeypatch):
    """Runs the real _call_openai through the real openai SDK with HTTP mocked at the
    transport, so an SDK upgrade that changes the request or parsing breaks this test."""
    import json
    from functools import partial

    import httpx2

    seen = {}
    model_reply = _ai_draft().model_dump()

    def handler(request):
        seen["url"], seen["body"] = str(request.url), json.loads(request.content)
        message = {"type": "message", "id": "msg_1", "role": "assistant", "status": "completed",
                   "content": [{"type": "output_text", "text": json.dumps(model_reply), "annotations": []}]}
        return httpx2.Response(200, json={
            "id": "resp_1", "object": "response", "created_at": 0, "model": "test", "status": "completed",
            "output": [message], "parallel_tool_calls": False, "tool_choice": "auto", "tools": []})

    monkeypatch.setattr(settings, "openai_api_key", "sk-test")
    monkeypatch.setattr(ai_service, "OpenAI", partial(
        ai_service.OpenAI, http_client=httpx2.Client(transport=httpx2.MockTransport(handler))))

    parsed = ai_service._call_openai(b"\xff\xd8jpeg", "Seller's details: fibre = Cotton")

    body = seen["body"]
    assert seen["url"].endswith("/v1/responses")
    assert [c["type"] for c in body["input"][0]["content"]] == ["input_text", "input_image"]
    assert body["input"][0]["content"][1]["image_url"].startswith("data:image/jpeg;base64,")
    assert body["text"]["format"]["type"] == "json_schema" and body["text"]["format"]["strict"] is True
    assert isinstance(parsed, AIListingDraft) and parsed.quality_grade == "A"


# ------------------------------------------------------------------ ai_kept on publish

def _publish(client, token, photo_url, draft, **changes):
    body = {**{k: draft[k] for k in DRAFT_FIELDS}, "photoUrl": photo_url, "aiDraftToken": draft["draftToken"]}
    res = client.post("/api/listings", json={**body, **changes}, headers=auth_header(token))
    assert res.status_code == 201, res.text
    return res.json()


def test_publishing_the_draft_unchanged_counts_as_kept(client, seeded, photo, no_key, db_session):
    draft = _describe(client, seeded[SELLER], photo).json()
    lot = _publish(client, seeded[SELLER], photo, draft, pricePerKg=200)  # price edits don't matter
    assert lot["aiKept"] is True

    stored = db_session.scalar(select(Listing).where(Listing.id == lot["id"]))
    assert stored.ai_raw["source"] == "fallback" and stored.ai_raw["title"] == draft["title"]


def test_editing_the_text_counts_as_not_kept(client, seeded, photo, no_key):
    draft = _describe(client, seeded[SELLER], photo).json()
    lot = _publish(client, seeded[SELLER], photo, draft, description=draft["description"] + " Very soft.")
    assert lot["aiKept"] is False


def test_missing_forged_or_foreign_tokens_are_not_counted(client, seeded, photo, no_key):
    draft = _describe(client, seeded[SELLER], photo).json()
    assert _publish(client, seeded[SELLER], photo, draft, aiDraftToken=None)["aiKept"] is None
    assert _publish(client, seeded[SELLER], photo, draft, aiDraftToken=draft["draftToken"] + "x")["aiKept"] is None

    # another seller can't reuse this seller's draft token
    their_photo = _upload(client, seeded[OTHER_SELLER])
    assert _publish(client, seeded[OTHER_SELLER], their_photo, draft)["aiKept"] is None


def test_draft_token_is_not_a_login_token(client, seeded, photo, no_key):
    draft = _describe(client, seeded[SELLER], photo).json()
    assert client.get("/api/auth/me", headers=auth_header(draft["draftToken"])).status_code == 401
