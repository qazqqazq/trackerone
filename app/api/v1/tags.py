from fastapi import APIRouter, Depends, HTTPException, status

from app.api.deps import CurrentUser, DbSession
from app.schemas.tag import TagCreate, TagRead
from app.services.tag_service import TagError, TagService
from app.utils.pagination import PaginatedResponse, PaginationParams

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("", response_model=PaginatedResponse[TagRead])
async def list_tags(
    db: DbSession,
    _user: CurrentUser,
    pagination: PaginationParams = Depends(),
):
    service = TagService(db)
    result = await service.list_tags(pagination)
    return PaginatedResponse[TagRead](
        items=[TagRead.model_validate(t) for t in result.items],
        total=result.total,
        page=result.page,
        per_page=result.per_page,
        pages=result.pages,
    )


@router.post("", response_model=TagRead, status_code=status.HTTP_201_CREATED)
async def create_tag(data: TagCreate, db: DbSession, user: CurrentUser):
    service = TagService(db)
    try:
        tag = await service.create_tag(data, user)
    except TagError as exc:
        code = status.HTTP_404_NOT_FOUND if "not found" in str(exc) else status.HTTP_400_BAD_REQUEST
        if "admin" in str(exc):
            code = status.HTTP_403_FORBIDDEN
        raise HTTPException(code, detail=str(exc)) from exc
    return TagRead.model_validate(tag)


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tag(tag_id: int, db: DbSession, user: CurrentUser):
    service = TagService(db)
    try:
        await service.delete_tag(tag_id, user)
    except TagError as exc:
        code = status.HTTP_404_NOT_FOUND if "not found" in str(exc) else status.HTTP_403_FORBIDDEN
        raise HTTPException(code, detail=str(exc)) from exc
