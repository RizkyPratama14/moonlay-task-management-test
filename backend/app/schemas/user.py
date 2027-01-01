from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr


class UserSummary(BaseModel):
    """Lightweight user representation nested inside Task responses."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr


class UserResponse(UserSummary):
    """Full user representation returned by GET /users and /auth/me."""

    role: str
    created_at: datetime
