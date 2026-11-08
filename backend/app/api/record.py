from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.schema import AutosaveIn, RecordIn, RecordUpdate
from app.service import record_service

router = APIRouter(
    prefix="/records", tags=["records"], dependencies=[Depends(get_current_user)]
)


@router.get("")
async def list_records(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: int | None = None,
    tag_id: int | None = None,
    mood: str = "",
    record_type: int | None = None,
    start_date: str = "",
    end_date: str = "",
    has_photo: bool | None = None,
    has_text: bool | None = None,
    is_draft: bool = False,
    include_note: bool = False,
    order: str = "desc",
    keyword: str = "",
):
    return ok(
        await record_service.list_records(
            db,
            user_id,
            page=page,
            page_size=page_size,
            category_id=category_id,
            tag_id=tag_id,
            mood=mood,
            record_type=record_type,
            start_date=start_date,
            end_date=end_date,
            has_photo=has_photo,
            has_text=has_text,
            is_draft=is_draft,
            include_note=include_note,
            order=order,
            keyword=keyword,
        )
    )


@router.get("/drafts")
async def list_drafts(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    return ok(await record_service.list_records(db, user_id, page=page, page_size=page_size, is_draft=True, include_note=True))


@router.get("/{record_id}")
async def get_record(
    record_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await record_service.get_record_detail(db, user_id, record_id))


@router.post("")
async def create_record(
    payload: RecordIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await record_service.create_record(db, user_id, payload))


@router.put("/{record_id}")
async def update_record(
    record_id: int,
    payload: RecordUpdate,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await record_service.update_record(db, user_id, record_id, payload))


@router.delete("/{record_id}")
async def delete_record(
    record_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await record_service.delete_record(db, user_id, record_id)
    return ok(None)


@router.post("/autosave")
async def autosave(
    payload: AutosaveIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await record_service.autosave(db, user_id, payload))
