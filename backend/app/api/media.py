from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.schema import MediaIn, MediaUpdate, QuoteIn
from app.service import media_service

router = APIRouter(tags=["media"], dependencies=[Depends(get_current_user)])


# ---------- 收藏馆 ----------

@router.get("/media")
async def list_media(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    type: str | None = None,
    status: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return ok(await media_service.list_media(db, user_id, type_=type, status=status, page=page, page_size=page_size))


@router.post("/media")
async def create_media(
    payload: MediaIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await media_service.create_media(db, user_id, payload))


@router.put("/media/{media_id}")
async def update_media(
    media_id: int,
    payload: MediaUpdate,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await media_service.update_media(db, user_id, media_id, payload))


@router.delete("/media/{media_id}")
async def delete_media(
    media_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await media_service.delete_media(db, user_id, media_id)
    return ok(None)


# ---------- 摘抄 ----------

@router.get("/quotes")
async def list_quotes(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    media_id: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return ok(await media_service.list_quotes(db, user_id, media_id=media_id, page=page, page_size=page_size))


@router.post("/quotes")
async def create_quote(
    payload: QuoteIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await media_service.create_quote(db, user_id, payload))


@router.delete("/quotes/{quote_id}")
async def delete_quote(
    quote_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await media_service.delete_quote(db, user_id, quote_id)
    return ok(None)
