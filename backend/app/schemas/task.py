from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.task import TaskStatus
from app.schemas.user import UserSummary


class TaskBase(BaseModel):
    """Shared task fields for creation and validation."""

    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: TaskStatus = Field(default=TaskStatus.TODO)
    deadline: Optional[date] = None
    assignee_id: Optional[int] = Field(default=None, ge=1)


class TaskCreate(TaskBase):
    """Payload for creating a new task."""
    pass


class TaskUpdate(BaseModel):
    """Payload for updating an existing task (PUT/PATCH)."""

    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[TaskStatus] = None
    deadline: Optional[date] = None
    assignee_id: Optional[int] = Field(default=None, ge=1)


class TaskResponse(BaseModel):
    """Serialized task returned by task endpoints."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: Optional[str]
    status: str
    deadline: Optional[date]
    assignee_id: Optional[int]
    assignee: Optional[UserSummary]
    created_at: datetime
    updated_at: datetime
