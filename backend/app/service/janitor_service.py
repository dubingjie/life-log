"""定时清理：过期 session、回收站 30 天到期项（含图片文件）。

随应用生命周期启动的 asyncio 后台循环，每天跑一次，不引入额外依赖。
"""
import asyncio
import logging
from datetime import datetime, timedelta
from pathlib import Path

from sqlalchemy import delete as sql_delete
from sqlalchemy import select

from app.config import settings
from app.database import SessionLocal
from app.models.orm import Photo, Record, RecordLink, RecordTag, Session

logger = logging.getLogger("janitor")

RECYCLE_RETENTION_DAYS = 30
_INTERVAL_SECONDS = 24 * 60 * 60


async def _purge_expired_sessions(db) -> int:
    result = await db.execute(sql_delete(Session).where(Session.expire_at < datetime.now()))
    return result.rowcount or 0


def _remove_photo_files(photo: Photo) -> None:
    for rel in {photo.original_path, photo.medium_path, photo.thumbnail_path, photo.processed_path}:
        if not rel:
            continue
        path = Path(settings.storage_dir) / rel
        try:
            path.unlink(missing_ok=True)
        except OSError:
            logger.warning("删除图片文件失败: %s", path)


async def _purge_recycle_bin(db) -> tuple[int, int]:
    cutoff = datetime.now() - timedelta(days=RECYCLE_RETENTION_DAYS)

    records = (
        (
            await db.execute(
                select(Record).where(Record.is_deleted == 1, Record.deleted_at < cutoff)
            )
        )
        .scalars()
        .all()
    )
    for rec in records:
        await db.execute(sql_delete(RecordTag).where(RecordTag.record_id == rec.id))
        await db.execute(sql_delete(RecordLink).where(RecordLink.record_id == rec.id))
        await db.delete(rec)

    photos = (
        (
            await db.execute(
                select(Photo).where(Photo.is_deleted == 1, Photo.deleted_at < cutoff)
            )
        )
        .scalars()
        .all()
    )
    for photo in photos:
        _remove_photo_files(photo)
        await db.delete(photo)

    return len(records), len(photos)


async def run_once() -> None:
    async with SessionLocal() as db:
        sessions = await _purge_expired_sessions(db)
        records, photos = await _purge_recycle_bin(db)
        await db.commit()
    if sessions or records or photos:
        logger.info(
            "定时清理：过期 session %d 个，回收站记录 %d 条、图片 %d 张",
            sessions, records, photos,
        )


async def loop_forever() -> None:
    while True:
        try:
            await run_once()
        except Exception:
            logger.exception("定时清理执行失败")
        await asyncio.sleep(_INTERVAL_SECONDS)


def start() -> asyncio.Task:
    return asyncio.create_task(loop_forever())
