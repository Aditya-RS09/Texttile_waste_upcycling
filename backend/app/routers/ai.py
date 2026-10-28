"""Step 2 of "Post scrap": photo + weight/fibre/colour -> a priced listing draft.

    1. POST /api/uploads/photo   -> photoUrl
    2. POST /api/ai/describe     -> draft + draftToken   (this file)
    3. POST /api/listings        -> published lot (send draftToken back as aiDraftToken)
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.db.session import get_db
from app.models import User, UserRole
from app.schemas.ai import DescribeIn, DraftOut
from app.services import ai_service
from app.services.draft_tokens import sign_draft
from app.services.storage import is_our_photo

router = APIRouter(prefix="/ai", tags=["ai"])


@router.post("/describe", response_model=DraftOut)
def describe_lot(
    body: DescribeIn,
    seller: User = Depends(require_role(UserRole.seller)),
    db: Session = Depends(get_db),
) -> DraftOut:
    # plain `def`: the OpenAI call blocks, so FastAPI runs this in its thread pool
    if not is_our_photo(body.photo_url):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Upload the photo with /api/uploads/photo first, then send the photoUrl it returned.",
        )
    draft = ai_service.describe(
        db, photo_url=body.photo_url, weight_kg=body.weight_kg, fibre=body.fibre, colour=body.colour
    )
    token = sign_draft(draft.model_dump(mode="json"), seller.id)
    return DraftOut(**draft.model_dump(), draft_token=token)
