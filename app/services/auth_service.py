from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepository
from app.schemas.user import TokenPair, UserCreate


class AuthError(Exception):
    pass


class AuthService:
    REFRESH_PREFIX = "refresh:"

    def __init__(self, session: AsyncSession, redis: Redis):
        self.users = UserRepository(session)
        self.redis = redis

    async def register(self, data: UserCreate) -> User:
        if await self.users.get_by_email(data.email):
            raise AuthError("email already registered")
        if await self.users.get_by_username(data.username):
            raise AuthError("username taken")

        user = User(
            email=data.email,
            username=data.username,
            hashed_password=hash_password(data.password),
            role=UserRole.user,
        )
        return await self.users.create(user)

    async def login(self, email: str, password: str) -> TokenPair:
        user = await self.users.get_by_email(email)
        if not user or not verify_password(password, user.hashed_password):
            raise AuthError("invalid credentials")
        if not user.is_active:
            raise AuthError("account disabled")

        return await self._issue_tokens(user)

    async def refresh(self, refresh_token: str) -> TokenPair:
        try:
            payload = decode_token(refresh_token)
        except ValueError as exc:
            raise AuthError("invalid refresh token") from exc

        if payload.get("type") != "refresh":
            raise AuthError("wrong token type")

        jti = payload.get("jti")
        sub = payload.get("sub")
        if not jti or not sub:
            raise AuthError("malformed token")

        stored = await self.redis.get(f"{self.REFRESH_PREFIX}{jti}")
        if not stored:
            raise AuthError("refresh token revoked or expired")

        user = await self.users.get_by_id(int(sub))
        if not user or not user.is_active:
            raise AuthError("user not found")

        await self.redis.delete(f"{self.REFRESH_PREFIX}{jti}")
        return await self._issue_tokens(user)

    async def logout(self, refresh_token: str) -> None:
        try:
            payload = decode_token(refresh_token)
        except ValueError:
            return
        jti = payload.get("jti")
        if jti:
            await self.redis.delete(f"{self.REFRESH_PREFIX}{jti}")

    async def _issue_tokens(self, user: User) -> TokenPair:
        access, expires_in = create_access_token(str(user.id), user.role.value)
        refresh, jti, ttl = create_refresh_token(str(user.id))
        await self.redis.setex(f"{self.REFRESH_PREFIX}{jti}", ttl, str(user.id))
        return TokenPair(
            access_token=access,
            refresh_token=refresh,
            expires_in=expires_in,
        )
