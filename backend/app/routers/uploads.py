"""Photo upload. Step 1 of "Post scrap": the photo goes up first, then its URL
is sent to /api/ai/describe (Phase 2) and finally to POST /api/listings."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.core.deps import require_role
from app.models import User, UserRole
from app.schemas.base import CamelModel
from app.services.storage import MAX_BYTES, PhotoRejected, save_photo

router = APIRouter(prefix="/uploads", tags=["uploads"])


class UploadOut(CamelModel):
    photo_url: str
    thumb_url: str
    swatch: str


@router.post("/photo", response_model=UploadOut, status_code=201)
def upload_photo(
    file: UploadFile = File(description="JPG, PNG or WebP, up to 5 MB"),
    _seller: User = Depends(require_role(UserRole.seller)),
) -> UploadOut:
    # plain `def`: FastAPI runs it in a thread pool, so Pillow's work doesn't block the event loop.
    # Reading one byte past the limit is enough to know the file is too big.
    data = file.file.read(MAX_BYTES + 1)
    try:
        saved = save_photo(data, file.content_type)
    except PhotoRejected as exc:
        raise HTTPException(exc.status_code, exc.detail)
    return UploadOut(photo_url=saved.url, thumb_url=saved.thumb_url, swatch=saved.swatch_hex)
