from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.task import Task, TaskStatus
from app.models.user import User
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate

router = APIRouter(prefix="/tasks", tags=["Tasks"])


def _get_task_or_404(db: Session, task_id: int) -> Task:
    task = db.scalar(
        select(Task).options(joinedload(Task.assignee)).where(Task.id == task_id)
    )
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} not found.",
        )
    return task


def _validate_assignee_exists(db: Session, assignee_id: Optional[int]) -> None:
    if assignee_id is not None and db.get(User, assignee_id) is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Assignee user with id {assignee_id} does not exist.",
        )


@router.get("", response_model=List[TaskResponse], summary="List all tasks")
def list_tasks(
    status_filter: Optional[TaskStatus] = Query(default=None, alias="status"),
    assignee_id: Optional[int] = Query(default=None, ge=1),
    search: Optional[str] = Query(default=None, min_length=1, max_length=100),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> List[TaskResponse]:
    """List tasks with optional filtering by status, assignee, or search keyword."""
    stmt = select(Task).options(joinedload(Task.assignee)).order_by(Task.id.desc())

    if status_filter is not None:
        stmt = stmt.where(Task.status == status_filter.value)
    if assignee_id is not None:
        stmt = stmt.where(Task.assignee_id == assignee_id)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(Task.title.ilike(pattern), Task.description.ilike(pattern))
        )

    tasks = db.scalars(stmt).all()
    return [TaskResponse.model_validate(t) for t in tasks]


@router.get("/{task_id}", response_model=TaskResponse, summary="Get task by ID")
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> TaskResponse:
    """Retrieve a single task by ID."""
    task = _get_task_or_404(db, task_id)
    return TaskResponse.model_validate(task)


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new task",
)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> TaskResponse:
    """Create a new task and optionally assign it to a user."""
    _validate_assignee_exists(db, payload.assignee_id)

    task = Task(
        title=payload.title.strip(),
        description=payload.description.strip() if payload.description else None,
        status=payload.status.value,
        deadline=payload.deadline,
        assignee_id=payload.assignee_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return TaskResponse.model_validate(_get_task_or_404(db, task.id))


@router.put("/{task_id}", response_model=TaskResponse, summary="Update a task (full/partial)")
@router.patch("/{task_id}", response_model=TaskResponse, summary="Partially update a task")
def update_task(
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> TaskResponse:
    """Update task fields including title, description, status, deadline, or assignee."""
    task = _get_task_or_404(db, task_id)
    update_data = payload.model_dump(exclude_unset=True)

    if "assignee_id" in update_data:
        _validate_assignee_exists(db, update_data["assignee_id"])

    for field, value in update_data.items():
        if field == "status" and value is not None:
            setattr(task, field, value.value if isinstance(value, TaskStatus) else value)
        elif field == "title" and value is not None:
            setattr(task, field, value.strip())
        elif field == "description":
            setattr(task, field, value.strip() if isinstance(value, str) and value.strip() else None)
        else:
            setattr(task, field, value)

    db.commit()
    db.refresh(task)
    return TaskResponse.model_validate(_get_task_or_404(db, task.id))


@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a task",
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    """Delete a task permanently by ID."""
    task = _get_task_or_404(db, task_id)
    db.delete(task)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
