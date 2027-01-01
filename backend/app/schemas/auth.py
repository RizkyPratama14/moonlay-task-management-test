from pydantic import BaseModel, EmailStr, Field

from app.schemas.user import UserResponse


class LoginRequest(BaseModel):
    """Credentials payload for POST /auth/login."""

    email: EmailStr
    password: str = Field(..., min_length=1)


class TokenResponse(BaseModel):
    """JWT access token response along with authenticated user info."""

    access_token: str
    token_type: str = "bearer"
    user: UserResponse
