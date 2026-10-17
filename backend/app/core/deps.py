"""Reusable FastAPI dependencies.

    @router.get("/listings/mine")
    def my_listings(user: User = Depends(require_role(UserRole.seller)), db: Session = Depends(get_db)):
        ...
"""

from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import User, UserRole

# HTTPBearer gives /docs an "Authorize" box where you paste the token from /api/auth/login
bearer = HTTPBearer(auto_error=False)


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> User:
    if creds is None:
        raise _unauthorized("Not logged in.")
    try:
        payload = decode_access_token(creds.credentials)
        user_id = int(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise _unauthorized("Session expired or invalid. Please log in again.")

    user = db.get(User, user_id)
    if user is None:
        raise _unauthorized("Account no longer exists.")
    return user


def require_role(*roles: UserRole) -> Callable[..., User]:
    """Only let these roles through. The role is read from the database,
    never from the client, so editing localStorage in the browser doesn't help."""

    def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This action is not available for your account type.",
            )
        return user

    return checker
