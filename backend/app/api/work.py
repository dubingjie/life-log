from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.schema import SortIn, WorkIn, WorkUpdate
from app.service import work_service

router = APIRouter(prefix="/works", tags=["works"], dependencies=[Depends(get_current_user)])


@router.get("")
async def list_works(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    status: int | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    order: str = "asc",
):
    return ok(await work_service.list_works(db, user_id, status=status, page=page, page_size=page_size, order=order))


@router.get("/{work_id}")
async def get_work(
    work_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await work_service.get_work(db, user_id, work_id))


@router.post("")
async def create_work(
    payload: WorkIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await work_service.create_work(db, user_id, payload))


@router.put("/{work_id}")
async def update_work(
    work_id: int,
    payload: WorkUpdate,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await work_service.update_work(db, user_id, work_id, payload))


@router.delete("/{work_id}")
async def delete_work(
    work_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await work_service.delete_work(db, user_id, work_id)
    return ok(None)


@router.patch("/sort")
async def sort_works(
    payload: SortIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await work_service.sort_works(db, user_id, payload.items)
    return ok(None)
