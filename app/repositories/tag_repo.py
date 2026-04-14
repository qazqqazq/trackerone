from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.task import Tag


class TagRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, tag_id: int) -> Tag | None:
        return await self.session.get(Tag, tag_id)

    async def get_by_name(self, name: str) -> Tag | None:
        result = await self.session.execute(select(Tag).where(Tag.name == name))
        return result.scalar_one_or_none()

    async def list_all(self, offset: int = 0, limit: int = 100) -> list[Tag]:
        result = await self.session.execute(
            select(Tag).order_by(Tag.name).offset(offset).limit(limit)
        )
        return list(result.scalars().all())

    async def count(self) -> int:
        from sqlalchemy import func

        result = await self.session.execute(select(func.count()).select_from(Tag))
        return result.scalar_one()

    async def create(self, tag: Tag) -> Tag:
        self.session.add(tag)
        await self.session.flush()
        await self.session.refresh(tag)
        return tag

    async def delete(self, tag: Tag) -> None:
        await self.session.delete(tag)
