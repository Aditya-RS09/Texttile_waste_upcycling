from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, computed_field, field_validator

from app.models import UserRole
from app.schemas.base import CamelModel


class SignupIn(CamelModel):
    """Same fields the React Signup form sends (extra ones like `confirm` are ignored)."""

    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6)
    role: Literal["seller", "buyer"]  # admins are created by the seed script, not by signup
    city: str = Field(min_length=1, max_length=120)
    phone: str = Field(pattern=r"^[0-9+\s-]{10,15}$")
    business_type: str = Field(min_length=1, max_length=120)

    @field_validator("password")
    @classmethod
    def password_fits_bcrypt(cls, value: str) -> str:
        # bcrypt only looks at the first 72 bytes and newer versions refuse longer input
        if len(value.encode()) > 72:
            raise ValueError("Password is too long (max 72 bytes).")
        return value


class LoginIn(CamelModel):
    email: EmailStr
    password: str = Field(min_length=1)


class UserOut(CamelModel):
    """The `user` object the frontend keeps in AuthContext. Never includes the password hash."""

    id: int
    name: str
    contact_person: str | None = None
    email: str
    role: UserRole
    city: str
    state: str | None = None
    phone: str
    business_type: str | None = None
    gst: str | None = None
    interests: list[str] = []
    verified: bool
    created_at: datetime = Field(exclude=True)

    @computed_field(alias="joinedOn")
    @property
    def joined_on(self) -> str:
        return self.created_at.date().isoformat()


class TokenOut(CamelModel):
    token: str
    token_type: str = "bearer"
    user: UserOut
