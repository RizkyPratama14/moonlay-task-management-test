from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("", response_model=List[UserResponse], summary="List all users / assignees")
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[UserResponse]:
    """Return all registered users sorted by name for task assignee selection."""
    users = db.scalars(select(User).order_by(User.name.asc())).all()
    return [UserResponse.model_validate(u) for u in users]
