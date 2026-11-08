from fastapi import APIRouter, Depends, Form, Query, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.schema import PhotoPatch
from app.service import photo_service

router = APIRouter(
    prefix="/photos", tags=["photos"], dependencies=[Depends(get_current_user)]
)


@router.post("")
async def upload(
    file: UploadFile,
    record_id: int | None = Form(None),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await photo_service.upload_photo(db, user_id, file, record_id))


@router.get("")
async def list_photos(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    record_id: int | None = None,
    has_processed: bool | None = None,
    start_date: str = "",
    end_date: str = "",
):
    return ok(
        await photo_service.list_photos(
            db,
            user_id,
            page=page,
            page_size=page_size,
            record_id=record_id,
            has_processed=has_processed,
            start_date=start_date,
            end_date=end_date,
        )
    )


@router.get("/{photo_id}")
async def get_photo(
    photo_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await photo_service.get_photo(db, user_id, photo_id))


@router.patch("/{photo_id}")
async def patch_photo(
    photo_id: int,
    payload: PhotoPatch,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(
        await photo_service.patch_photo(
            db,
            user_id,
            photo_id,
            record_id=payload.record_id,
            sort=payload.sort,
            is_cover=payload.is_cover,
            fields_set=payload.model_fields_set,
        )
    )


@router.post("/{photo_id}/rendered")
async def upload_rendered(
    photo_id: int,
    file: UploadFile,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await photo_service.upload_rendered(db, user_id, photo_id, file))


@router.delete("/{photo_id}")
async def delete_photo(
    photo_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await photo_service.delete_photo(db, user_id, photo_id)
    return ok(None)
