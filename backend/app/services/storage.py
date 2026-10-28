"""Where fabric photos live.

The rest of the app only calls `save_photo()`, `thumb_url_for()` and
`is_our_photo()`, so moving from local disk (dev) to Cloudinary/S3 (Phase 12)
means changing this one file.

Local layout:  <UPLOAD_DIR>/<32-hex>.jpg  and  <32-hex>_thumb.jpg,
served by the StaticFiles mount in app/main.py at /uploads/...
"""

import re
import uuid
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings

MAX_BYTES = 5 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}
# some clients (Flutter's http package by default) send no specific type; the
# decoded-format check below is the real gate, the header only catches obvious mistakes
GENERIC_CONTENT_TYPES = {None, "", "application/octet-stream"}
ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}  # checked on the decoded file, headers can lie
MAX_PIXELS = 40_000_000  # ~ a 48 MP phone photo; refuses decompression bombs
MAIN_SIDE = 1024  # keeps pages fast (PPT target: < 2 s) and AI calls cheap
THUMB_SIDE = 400  # what ListingCard shows in grids

_OUR_URL = re.compile(r"/uploads/[0-9a-f]{32}\.jpg")


class PhotoRejected(Exception):
    """Raised for files we won't store. The router turns it into an HTTP error."""

    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass
class SavedPhoto:
    url: str
    thumb_url: str
    swatch_hex: str  # dominant colour, used as the card placeholder colour


def save_photo(data: bytes, content_type: str | None) -> SavedPhoto:
    if len(data) > MAX_BYTES:
        raise PhotoRejected(413, "Photo is too large. The limit is 5 MB.")
    if content_type not in ALLOWED_CONTENT_TYPES | GENERIC_CONTENT_TYPES:
        raise PhotoRejected(415, "Upload a JPG, PNG or WebP photo.")

    try:
        img = Image.open(BytesIO(data))
        if img.format not in ALLOWED_FORMATS:
            raise PhotoRejected(415, "Upload a JPG, PNG or WebP photo.")
        if img.width * img.height > MAX_PIXELS:
            raise PhotoRejected(413, "Photo resolution is too high.")
        img.load()
    except PhotoRejected:
        raise
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise PhotoRejected(415, "That file isn't a readable image.")

    # phones store rotation in EXIF; bake it in so the photo isn't sideways
    img = ImageOps.exif_transpose(img).convert("RGB")

    main = img.copy()
    main.thumbnail((MAIN_SIDE, MAIN_SIDE))
    thumb = img.copy()
    thumb.thumbnail((THUMB_SIDE, THUMB_SIDE))

    folder = Path(settings.upload_dir)
    folder.mkdir(parents=True, exist_ok=True)
    name = uuid.uuid4().hex  # random names: no collisions, no user-controlled paths
    main.save(folder / f"{name}.jpg", "JPEG", quality=85, optimize=True)
    thumb.save(folder / f"{name}_thumb.jpg", "JPEG", quality=80, optimize=True)

    return SavedPhoto(
        url=f"/uploads/{name}.jpg",
        thumb_url=f"/uploads/{name}_thumb.jpg",
        swatch_hex=dominant_colour(thumb),
    )


def dominant_colour(img: Image.Image) -> str:
    """Most common colour after reducing the photo to a 5-colour palette."""
    small = img.resize((64, 64)).convert("P", palette=Image.Palette.ADAPTIVE, colors=5)
    palette = small.getpalette() or []
    _count, index = max(small.getcolors())
    r, g, b = palette[index * 3 : index * 3 + 3]
    return f"#{r:02X}{g:02X}{b:02X}"


def is_our_photo(url: str) -> bool:
    """True only for a photo this server stored, so listings can't point at
    arbitrary external URLs or other paths."""
    if not _OUR_URL.fullmatch(url):
        return False
    return (Path(settings.upload_dir) / url.removeprefix("/uploads/")).is_file()


def read_photo(url: str) -> bytes:
    """Bytes of a photo we stored (the 1024 px JPEG), e.g. to send to the AI.
    Callers must check is_our_photo(url) first."""
    return (Path(settings.upload_dir) / url.removeprefix("/uploads/")).read_bytes()


def thumb_url_for(url: str | None) -> str | None:
    if url and _OUR_URL.fullmatch(url):
        return url.removesuffix(".jpg") + "_thumb.jpg"
    return url
