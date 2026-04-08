from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.task import Tag, Task, task_tags
from app.models.task import TaskPriority, TaskStatus
from app.schemas.task import TaskFilter


class TaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    def _base_query(self, filters: TaskFilter | None = None):
        q = select(Task).options(selectinload(Task.tags))
        if not filters:
            return q

        if filters.status:
            q = q.where(Task.status == filters.status)
        if filters.priority:
            q = q.where(Task.priority == filters.priority)
        if filters.assignee_id is not None:
            q = q.where(Task.assignee_id == filters.assignee_id)
        if filters.tag_id:
            q = q.join(task_tags).where(task_tags.c.tag_id == filters.tag_id)
        if filters.search:
            pattern = f"%{filters.search}%"
            q = q.where(
                or_(
                    Task.title.ilike(pattern),
                    Task.description.ilike(pattern),
                )
            )
        return q

    async def get_by_id(self, task_id: int) -> Task | None:
        result = await self.session.execute(
            select(Task).options(selectinload(Task.tags)).where(Task.id == task_id)
        )
        return result.scalar_one_or_none()

    async def list_tasks(
        self,
        filters: TaskFilter | None,
        offset: int,
        limit: int,
        *,
        creator_id: int | None = None,
    ) -> list[Task]:
        q = self._base_query(filters).order_by(Task.updated_at.desc())
        if creator_id is not None:
            q = q.where(Task.creator_id == creator_id)
        q = q.offset(offset).limit(limit)
        result = await self.session.execute(q)
        return list(result.scalars().unique().all())

    async def count_tasks(
        self,
        filters: TaskFilter | None,
        *,
        creator_id: int | None = None,
    ) -> int:
        q = select(func.count()).select_from(Task)
        if filters:
            if filters.status:
                q = q.where(Task.status == filters.status)
            if filters.priority:
                q = q.where(Task.priority == filters.priority)
            if filters.assignee_id is not None:
                q = q.where(Task.assignee_id == filters.assignee_id)
            if filters.tag_id:
                q = q.join(task_tags).where(task_tags.c.tag_id == filters.tag_id)
            if filters.search:
                pattern = f"%{filters.search}%"
                q = q.where(
                    or_(
                        Task.title.ilike(pattern),
                        Task.description.ilike(pattern),
                    )
                )
        if creator_id is not None:
            q = q.where(Task.creator_id == creator_id)
        result = await self.session.execute(q)
        return result.scalar_one()

    async def create(self, task: Task) -> Task:
        self.session.add(task)
        await self.session.flush()
        await self.session.refresh(task, attribute_names=["tags"])
        return await self.get_by_id(task.id)  # type: ignore[return-value]

    async def delete(self, task: Task) -> None:
        await self.session.delete(task)

    async def load_tags(self, tag_ids: list[int]) -> list[Tag]:
        if not tag_ids:
            return []
        result = await self.session.execute(select(Tag).where(Tag.id.in_(tag_ids)))
        return list(result.scalars().all())
