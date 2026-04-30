import os
from collections.abc import AsyncGenerator
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ.setdefault("JWT_SECRET", "test-secret-key-for-pytest-only")
os.environ.setdefault("DEBUG", "true")

from app.db.base import Base
from app.db.session import get_db
from app.main import app
from app.utils import redis_client


@pytest.fixture
def fake_redis():
    store: dict[str, str] = {}
    ttl: dict[str, int] = {}

    mock = AsyncMock()

    async def get(key: str):
        return store.get(key)

    async def setex(key: str, seconds: int, value: str):
        store[key] = value
        ttl[key] = seconds

    async def delete(key: str):
        store.pop(key, None)

    async def incr(key: str):
        val = int(store.get(key, "0")) + 1
        store[key] = str(val)
        return val

    async def expire(key: str, seconds: int):
        ttl[key] = seconds

    async def ping():
        return True

    mock.get = get
    mock.setex = setex
    mock.delete = delete
    mock.incr = incr
    mock.expire = expire
    mock.ping = ping
    return mock


@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_engine, fake_redis) -> AsyncGenerator[AsyncClient, None]:
    session_factory = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def override_get_db():
        async with session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    async def override_redis():
        return fake_redis

    app.dependency_overrides[get_db] = override_get_db
    redis_client._redis = fake_redis

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    app.dependency_overrides.clear()
    redis_client._redis = None
