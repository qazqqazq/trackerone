from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Task
from app.models.user import User, UserRole
from app.repositories.task_repo import TaskRepository
from app.schemas.task import TaskCreate, TaskFilter, TaskUpdate
from app.utils.pagination import PaginatedResponse, PaginationParams


class TaskNotFound(Exception):
    pass


class TaskForbidden(Exception):
    pass


class TaskService:
    def __init__(self, session: AsyncSession):
        self.repo = TaskRepository(session)

    async def list_tasks(
        self,
        current_user: User,
        filters: TaskFilter,
        pagination: PaginationParams,
    ) -> PaginatedResponse[Task]:
        creator_filter = None if current_user.role == UserRole.admin else current_user.id
        items = await self.repo.list_tasks(
            filters,
            pagination.offset,
            pagination.per_page,
            creator_id=creator_filter,
        )
        total = await self.repo.count_tasks(filters, creator_id=creator_filter)
        return PaginatedResponse.from_items(
            items, total, pagination.page, pagination.per_page
        )

    async def get_task(self, task_id: int, current_user: User) -> Task:
        task = await self.repo.get_by_id(task_id)
        if not task:
            raise TaskNotFound()
        self._check_read_access(task, current_user)
        return task

    async def create_task(self, data: TaskCreate, current_user: User) -> Task:
        task = Task(
            title=data.title,
            description=data.description,
            status=data.status,
            priority=data.priority,
            creator_id=current_user.id,
            assignee_id=data.assignee_id,
        )
        if data.tag_ids:
            task.tags = await self.repo.load_tags(data.tag_ids)
        return await self.repo.create(task)

    async def update_task(self, task_id: int, data: TaskUpdate, current_user: User) -> Task:
        task = await self.get_task(task_id, current_user)
        self._check_write_access(task, current_user)

        update_data = data.model_dump(exclude_unset=True)
        tag_ids = update_data.pop("tag_ids", None)
        for field, value in update_data.items():
            setattr(task, field, value)
        if tag_ids is not None:
            task.tags = await self.repo.load_tags(tag_ids)

        await self.repo.session.flush()
        refreshed = await self.repo.get_by_id(task.id)
        return refreshed  # type: ignore[return-value]

    async def delete_task(self, task_id: int, current_user: User) -> None:
        task = await self.get_task(task_id, current_user)
        self._check_write_access(task, current_user)
        await self.repo.delete(task)

    def _check_read_access(self, task: Task, user: User) -> None:
        if user.role == UserRole.admin:
            return
        if task.creator_id != user.id and task.assignee_id != user.id:
            raise TaskForbidden()

    def _check_write_access(self, task: Task, user: User) -> None:
        if user.role == UserRole.admin:
            return
        if task.creator_id != user.id:
            raise TaskForbidden()
