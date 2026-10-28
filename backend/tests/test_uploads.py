import re

from PIL import Image

from tests.conftest import auth_header, image_bytes

SELLER = "factory@reweave.in"
BUYER = "buyer@reweave.in"


def _upload(client, token, data, content_type="image/png", name="scrap.png"):
    return client.post(
        "/api/uploads/photo",
        files={"file": (name, data, content_type)},
        headers=auth_header(token),
    )


def test_seller_uploads_photo_and_gets_resized_copies(client, seeded, upload_dir):
    res = _upload(client, seeded[SELLER], image_bytes(size=(3000, 2000), colour=(59, 78, 119)))
    assert res.status_code == 201, res.text
    body = res.json()

    assert re.fullmatch(r"/uploads/[0-9a-f]{32}\.jpg", body["photoUrl"])
    assert body["thumbUrl"] == body["photoUrl"].replace(".jpg", "_thumb.jpg")
    assert body["swatch"] == "#3B4E77"  # dominant colour of a solid indigo image

    main = Image.open(upload_dir / body["photoUrl"].removeprefix("/uploads/"))
    thumb = Image.open(upload_dir / body["thumbUrl"].removeprefix("/uploads/"))
    assert max(main.size) == 1024 and max(thumb.size) == 400


def test_generic_content_type_is_fine_when_the_file_is_a_real_image(client, seeded, upload_dir):
    # Flutter's http package sends application/octet-stream unless told otherwise
    res = _upload(client, seeded[SELLER], image_bytes("JPEG"), "application/octet-stream", "photo.jpg")
    assert res.status_code == 201


def test_rejects_non_images_and_wrong_formats(client, seeded, upload_dir):
    token = seeded[SELLER]
    assert _upload(client, token, b"not an image at all", "image/jpeg").status_code == 415
    assert _upload(client, token, image_bytes("GIF"), "image/png").status_code == 415  # header lies
    assert _upload(client, token, image_bytes(), "text/plain").status_code == 415


def test_rejects_files_over_5mb(client, seeded, upload_dir):
    res = _upload(client, seeded[SELLER], b"\xff" * (5 * 1024 * 1024 + 1), "image/jpeg")
    assert res.status_code == 413


def test_only_sellers_can_upload(client, seeded, upload_dir):
    assert _upload(client, seeded[BUYER], image_bytes()).status_code == 403
    assert client.post("/api/uploads/photo", files={"file": ("a.png", image_bytes(), "image/png")}).status_code == 401
