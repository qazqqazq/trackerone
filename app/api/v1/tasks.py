from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.api.deps import CurrentUser, DbSession
from app.models.task import TaskPriority, TaskStatus
from app.schemas.task import TaskCreate, TaskFilter, TaskRead, TaskUpdate
from app.services.task_service import TaskForbidden, TaskNotFound, TaskService
from app.utils.pagination import PaginatedResponse, PaginationParams

router = APIRouter(prefix="/tasks", tags=["tasks"])


def task_filters(
    status: TaskStatus | None = None,
    priority: TaskPriority | None = None,
    assignee_id: int | None = None,
    tag_id: int | None = None,
    search: str | None = Query(default=None, max_length=100),
) -> TaskFilter:
    return TaskFilter(
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        tag_id=tag_id,
        search=search,
    )


@router.get("", response_model=PaginatedResponse[TaskRead])
async def list_tasks(
    db: DbSession,
    user: CurrentUser,
    pagination: PaginationParams = Depends(),
    filters: TaskFilter = Depends(task_filters),
):
    service = TaskService(db)
    result = await service.list_tasks(user, filters, pagination)
    return PaginatedResponse[TaskRead](
        items=[TaskRead.model_validate(t) for t in result.items],
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        pages=result.pages,
    )


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
async def create_task(data: TaskCreate, db: DbSession, user: CurrentUser):
    service = TaskService(db)
    task = await service.create_task(data, user)
    return TaskRead.model_validate(task)


@router.get("/{task_id}", response_model=TaskRead)
async def get_task(task_id: int, db: DbSession, user: CurrentUser):
    service = TaskService(db)
    try:
        task = await service.get_task(task_id, user)
    except TaskNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="task not found") from exc
    except TaskForbidden as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="access denied") from exc
    return TaskRead.model_validate(task)


@router.patch("/{task_id}", response_model=TaskRead)
async def update_task(task_id: int, data: TaskUpdate, db: DbSession, user: CurrentUser):
    service = TaskService(db)
    try:
        task = await service.update_task(task_id, data, user)
    except TaskNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="task not found") from exc
    except TaskForbidden as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="access denied") from exc
    return TaskRead.model_validate(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, db: DbSession, user: CurrentUser):
    service = TaskService(db)
    try:
        await service.delete_task(task_id, user)
    except TaskNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="task not found") from exc
    except TaskForbidden as exc:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="access denied") from exc
