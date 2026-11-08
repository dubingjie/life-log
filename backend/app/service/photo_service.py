import uuid
from datetime import datetime
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception import BizException, not_found
from app.common.image import (
    ALLOWED_EXTS,
    MEDIUM_LONG_EDGE,
    THUMB_LONG_EDGE,
    make_resized,
    verify_and_read_size,
)
from app.common.storage import storage
from app.config import settings
from app.models.orm import Photo, Record

EXT_BY_FORMAT = {"jpeg": ".jpg", "png": ".png", "webp": ".webp"}


def _serialize(photo: Photo, record_title: str = "") -> dict:
    return {
        "id": photo.id,
        "record_id": photo.record_id,
        "record_title": record_title,
        "original_path": storage.url(photo.original_path),
        "medium_path": storage.url(photo.medium_path or photo.original_path),
        "processed_path": storage.url(photo.processed_path),
        "thumbnail_path": storage.url(photo.thumbnail_path or photo.original_path),
        "width": photo.width,
        "height": photo.height,
        "file_size": photo.file_size,
        "is_cover": bool(photo.is_cover),
        "created_at": photo.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


async def upload_photo(
    db: AsyncSession, user_id: int, file: UploadFile, record_id: int | None = None
) -> dict:
    data = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        code, http = 41301, 413
        raise BizException(code, f"图片不能超过 {settings.max_upload_mb}MB", http)

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTS:
        code, http = 41501, 415
        raise BizException(code, "只支持 jpg / jpeg / png / webp", http)

    try:
        width, height, fmt = verify_and_read_size(data)
    except Exception:
        code, http = 41501, 415
        raise BizException(code, "文件不是有效的图片", http)
    real_ext = EXT_BY_FORMAT.get(fmt)
    if real_ext is None or (ext != real_ext and not (ext == ".jpg" and real_ext == ".jpg")):
        # 扩展名与实际格式不一致时以实际格式为准
        ext = real_ext

    name = f"{uuid.uuid4().hex}{ext}"
    original_rel = await storage.save_named(data, "original", name)
    medium_rel = await storage.save_named(make_resized(data, MEDIUM_LONG_EDGE), "medium", name)
    thumb_rel = await storage.save_named(make_resized(data, THUMB_LONG_EDGE), "thumbnail", name)

    if record_id:
        rec = await db.get(Record, record_id)
        if rec is None or rec.user_id != user_id or rec.is_deleted:
            raise not_found("记录不存在")

    photo = Photo(
        user_id=user_id,
        record_id=record_id,
        original_path=original_rel,
        medium_path=medium_rel,
        thumbnail_path=thumb_rel,
        file_name=(file.filename or "")[:255],
        file_size=len(data),
        mime_type=file.content_type or f"image/{fmt}",
        width=width,
        height=height,
    )
    db.add(photo)
    await db.flush()
    await db.commit()

    return {
        "id": photo.id,
        "original_path": storage.url(original_rel),
        "medium_path": storage.url(medium_rel),
        "thumbnail_path": storage.url(thumb_rel),
        "width": width,
        "height": height,
        "file_size": photo.file_size,
    }


async def list_photos(
    db: AsyncSession,
    user_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
    record_id: int | None = None,
    has_processed: bool | None = None,
    start_date: str = "",
    end_date: str = "",
) -> dict:
    stmt = select(Photo).where(Photo.user_id == user_id, Photo.is_deleted == 0)
    if record_id:
        stmt = stmt.where(Photo.record_id == record_id)
    if has_processed is True:
        stmt = stmt.where(Photo.processed_path != "")
    elif has_processed is False:
        stmt = stmt.where(Photo.processed_path == "")
    if start_date:
        stmt = stmt.where(Photo.created_at >= start_date)
    if end_date:
        stmt = stmt.where(Photo.created_at <= end_date + " 23:59:59" if len(end_date) == 10 else end_date)
    stmt = stmt.order_by(Photo.created_at.desc(), Photo.id.desc())

    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    photos = (
        (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    )

    record_ids = {p.record_id for p in photos if p.record_id}
    titles: dict[int, str] = {}
    if record_ids:
        rows = (
            await db.execute(select(Record.id, Record.title).where(Record.id.in_(record_ids)))
        ).all()
        titles = {r[0]: r[1] for r in rows}

    return {
        "list": [_serialize(p, titles.get(p.record_id, "")) for p in photos],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


async def get_photo(db: AsyncSession, user_id: int, photo_id: int) -> dict:
    photo = await _get_owned(db, user_id, photo_id)
    title = ""
    if photo.record_id:
        rec = await db.get(Record, photo.record_id)
        title = rec.title if rec else ""
    return _serialize(photo, title)


async def _get_owned(db: AsyncSession, user_id: int, photo_id: int) -> Photo:
    photo = (
        await db.execute(
            select(Photo).where(
                Photo.id == photo_id, Photo.user_id == user_id, Photo.is_deleted == 0
            )
        )
    ).scalar_one_or_none()
    if photo is None:
        raise not_found("图片不存在")
    return photo


async def patch_photo(
    db: AsyncSession,
    user_id: int,
    photo_id: int,
    *,
    record_id: int | None = None,
    sort: int | None = None,
    is_cover: bool | None = None,
    fields_set: set[str] | None = None,
) -> dict:
    photo = await _get_owned(db, user_id, photo_id)
    fields_set = fields_set or set()

    if "record_id" in fields_set:
        if record_id:
            rec = await db.get(Record, record_id)
            if rec is None or rec.user_id != user_id or rec.is_deleted:
                raise not_found("记录不存在")
        photo.record_id = record_id
    if sort is not None:
        photo.sort = sort
    if is_cover:
        # 每条记录至多一张封面
        if photo.record_id:
            others = (
                (
                    await db.execute(
                        select(Photo).where(
                            Photo.record_id == photo.record_id,
                            Photo.user_id == user_id,
                            Photo.id != photo.id,
                            Photo.is_deleted == 0,
                        )
                    )
                )
                .scalars()
                .all()
            )
            for other in others:
                other.is_cover = 0
        photo.is_cover = 1
    elif is_cover is False:
        photo.is_cover = 0

    await db.commit()
    return _serialize(photo)


async def upload_rendered(db: AsyncSession, user_id: int, photo_id: int, file: UploadFile) -> dict:
    photo = await _get_owned(db, user_id, photo_id)
    data = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024
    if len(data) > max_bytes:
        code, http = 41301, 413
        raise BizException(code, f"图片不能超过 {settings.max_upload_mb}MB", http)
    ext = Path(file.filename or ".jpg").suffix.lower()
    if ext not in ALLOWED_EXTS:
        ext = ".jpg"
    rel = await storage.save(data, "processed", ext)
    photo.processed_path = rel
    await db.commit()
    return {"id": photo.id, "processed_path": storage.url(rel)}


async def delete_photo(db: AsyncSession, user_id: int, photo_id: int) -> None:
    photo = await _get_owned(db, user_id, photo_id)
    photo.is_deleted = 1
    photo.deleted_at = datetime.now()
    photo.record_id = None
    await db.commit()
