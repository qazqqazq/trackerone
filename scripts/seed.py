"""Populate DB with demo data. Run: python -m scripts.seed"""

import asyncio
import logging

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import async_session_factory, engine
from app.models.task import Tag, Task, TaskPriority, TaskStatus
from app.models.user import User, UserRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("seed")


async def seed() -> None:
    async with async_session_factory() as session:
        existing = await session.execute(select(User).where(User.email == "admin@taskdesk.local"))
        if existing.scalar_one_or_none():
            logger.info("seed already applied, skipping")
            return

        admin = User(
            email="admin@taskdesk.local",
            username="admin",
            hashed_password=hash_password("admin12345"),
            role=UserRole.admin,
        )
        demo = User(
            email="demo@taskdesk.local",
            username="demo",
            hashed_password=hash_password("demo12345"),
            role=UserRole.user,
        )
        session.add_all([admin, demo])
        await session.flush()

        tags = [
            Tag(name="backend"),
            Tag(name="bug"),
            Tag(name="feature"),
        ]
        session.add_all(tags)
        await session.flush()

        tasks = [
            Task(
                title="Fix pagination on tasks list",
                description="per_page=100 sometimes returns duplicates — need to check join with tags",
                status=TaskStatus.open,
                priority=TaskPriority.high,
                creator_id=demo.id,
                assignee_id=demo.id,
                tags=[tags[0], tags[1]],
            ),
            Task(
                title="Add email notifications",
                description="out of scope for v1, but worth a ticket",
                status=TaskStatus.in_progress,
                priority=TaskPriority.low,
                creator_id=admin.id,
                assignee_id=demo.id,
                tags=[tags[2]],
            ),
            Task(
                title="Deploy staging",
                status=TaskStatus.done,
                priority=TaskPriority.medium,
                creator_id=admin.id,
                tags=[tags[0]],
            ),
        ]
        session.add_all(tasks)
        await session.commit()
        logger.info("seed done: admin@taskdesk.local / admin12345, demo@taskdesk.local / demo12345")


async def main() -> None:
    try:
        await seed()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
