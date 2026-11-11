import re
from pydantic import BaseModel, Field, field_validator

_EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_and_validate_email(value: str) -> str:
    cleaned = value.strip().lower()
    if not _EMAIL_REGEX.match(cleaned):
        raise ValueError("Please provide a valid email address.")
    return cleaned


class SignupRequest(BaseModel):
    """Payload to register a new traveler account."""

    name: str = Field(..., min_length=2, max_length=100, examples=["Alex Rivera"])
    email: str = Field(..., max_length=254, examples=["alex@example.com"])
    password: str = Field(..., min_length=6, max_length=128, examples=["SecurePass123!"])

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Name must be at least 2 characters.")
        return cleaned

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return _normalize_and_validate_email(v)


class LoginRequest(BaseModel):
    """Payload to sign in with email and password."""

    email: str = Field(..., max_length=254, examples=["alex@example.com"])
    password: str = Field(..., min_length=1, max_length=128, examples=["SecurePass123!"])

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        return _normalize_and_validate_email(v)


class UserPublic(BaseModel):
    """Public user profile returned to clients (never contains password hash)."""

    id: str = Field(..., description="Unique user identifier")
    name: str = Field(..., description="Display name")
    email: str = Field(..., description="Normalized email address")
    created_at: str = Field(..., description="ISO 8601 account creation timestamp")


class AuthResponse(BaseModel):
    """Authentication response containing JWT bearer token and user profile."""

    success: bool = Field(default=True)
    access_token: str = Field(..., description="Signed HS256 JWT access token")
    token_type: str = Field(default="bearer")
    expires_in: int = Field(..., description="Access token lifetime in seconds")
    user: UserPublic = Field(..., description="Authenticated user profile")
