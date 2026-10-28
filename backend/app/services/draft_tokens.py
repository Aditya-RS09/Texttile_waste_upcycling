"""Signed AI drafts, so "AI descriptions kept without editing" can't be faked.

/api/ai/describe returns the draft plus a token: the same draft, signed.
On publish the browser sends the token back; the server checks the signature
and compares the stored title/description with what is being published.

The signing key is the JWT secret plus a suffix, so a draft token can never
pass as a login token (get_current_user verifies with the plain secret).
"""

from datetime import datetime, timedelta, timezone

import jwt

from app.core.config import settings

_KEY_SUFFIX = ":ai-draft"
_LIFETIME = timedelta(hours=24)  # a seller may leave the post-scrap form open for a while


def _key() -> str:
    return settings.jwt_secret + _KEY_SUFFIX


def sign_draft(draft: dict, seller_id: int) -> str:
    now = datetime.now(timezone.utc)
    payload = {"sub": str(seller_id), "draft": draft, "iat": now, "exp": now + _LIFETIME}
    return jwt.encode(payload, _key(), algorithm=settings.jwt_algorithm)


def read_draft(token: str, seller_id: int) -> dict | None:
    """The signed draft, or None if the token is forged, expired or another seller's."""
    try:
        payload = jwt.decode(token, _key(), algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None
    if payload.get("sub") != str(seller_id) or not isinstance(payload.get("draft"), dict):
        return None
    return payload["draft"]


def kept_unedited(draft: dict, title: str, description: str) -> bool:
    return (
        str(draft.get("title", "")).strip() == title.strip()
        and str(draft.get("description", "")).strip() == description.strip()
    )
