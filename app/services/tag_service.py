from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Tag
from app.models.user import User, UserRole
from app.repositories.tag_repo import TagRepository
from app.schemas.tag import TagCreate
from app.utils.pagination import PaginatedResponse, PaginationParams


class TagError(Exception):
    pass


class TagService:
    def __init__(self, session: AsyncSession):
        self.repo = TagRepository(session)

    async def list_tags(self, pagination: PaginationParams) -> PaginatedResponse[Tag]:
        items = await self.repo.list_all(pagination.offset, pagination.per_page)
        total = await self.repo.count()
        return PaginatedResponse.from_items(
            items, total, pagination.page, pagination.per_page
        )

    async def create_tag(self, data: TagCreate, user: User) -> Tag:
        if user.role != UserRole.admin:
            raise TagError("admin only")
        existing = await self.repo.get_by_name(data.name.lower().strip())
        if existing:
            raise TagError("tag already exists")
        tag = Tag(name=data.name.lower().strip())
        return await self.repo.create(tag)

    async def delete_tag(self, tag_id: int, user: User) -> None:
        if user.role != UserRole.admin:
            raise TagError("admin only")
        tag = await self.repo.get_by_id(tag_id)
        if not tag:
            raise TagError("not found")
        await self.repo.delete(tag)
