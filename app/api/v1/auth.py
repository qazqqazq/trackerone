from fastapi import APIRouter, HTTPException, status

from app.api.deps import DbSession, RedisClient
from app.schemas.user import RefreshRequest, TokenPair, UserCreate, UserLogin, UserRead
from app.services.auth_service import AuthError, AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def register(data: UserCreate, db: DbSession, redis: RedisClient):
    service = AuthService(db, redis)
    try:
        user = await service.register(data)
    except AuthError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return user


@router.post("/login", response_model=TokenPair)
async def login(data: UserLogin, db: DbSession, redis: RedisClient):
    service = AuthService(db, redis)
    try:
        return await service.login(data.email, data.password)
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/refresh", response_model=TokenPair)
async def refresh_tokens(body: RefreshRequest, db: DbSession, redis: RedisClient):
    service = AuthService(db, redis)
    try:
        return await service.refresh(body.refresh_token)
    except AuthError as exc:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(body: RefreshRequest, db: DbSession, redis: RedisClient):
    service = AuthService(db, redis)
    await service.logout(body.refresh_token)
