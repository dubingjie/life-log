from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.exception import param_error
from app.common.response import ok
from app.database import get_db
from app.models.orm import Photo, Record

router = APIRouter(prefix="/recycle", tags=["recycle"], dependencies=[Depends(get_current_user)])

RETENTION_DAYS = 30


def _days_left(deleted_at: datetime) -> int:
    passed = (datetime.now() - deleted_at).days
    return max(RETENTION_DAYS - passed, 0)


@router.get("")
async def list_recycle(
    type: str = "record",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if type not in ("record", "photo"):
        raise param_error("回收站目前只支持记录和图片")
    model = Record if type == "record" else Photo
    stmt = (
        select(model)
        .where(model.user_id == user_id, model.is_deleted == 1)
        .order_by(model.deleted_at.desc())
    )
    items = ((await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all())
    from sqlalchemy import func

    total = (
        await db.execute(
            select(func.count()).select_from(model).where(
                model.user_id == user_id, model.is_deleted == 1
            )
        )
    ).scalar_one()
    result = []
    for item in items:
        title = item.title if type == "record" else item.file_name
        result.append(
            {
                "id": item.id,
                "type": type,
                "title": title or "（无标题）",
                "deleted_at": item.deleted_at.strftime("%Y-%m-%d %H:%M:%S"),
                "days_left": _days_left(item.deleted_at),
            }
        )
    return ok({"list": result, "total": total, "page": page, "page_size": page_size, "has_more": page * page_size < total})


@router.post("/{item_id}/restore")
async def restore(
    item_id: int,
    type: str = "record",
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if type not in ("record", "photo"):
        raise param_error("回收站目前只支持记录和图片")
    model = Record if type == "record" else Photo
    item = (
        await db.execute(
            select(model).where(
                model.id == item_id, model.user_id == user_id, model.is_deleted == 1
            )
        )
    ).scalar_one_or_none()
    if item is None:
        from app.common.exception import not_found

        raise not_found("回收站里没有这一项")
    item.is_deleted = 0
    item.deleted_at = None
    await db.commit()
    return ok(None)


@router.delete("/{item_id}")
async def hard_delete(
    item_id: int,
    type: str = "record",
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """彻底删除（物理删除数据库行，图片文件保留由定时任务清理）。"""
    if type not in ("record", "photo"):
        raise param_error("回收站目前只支持记录和图片")
    model = Record if type == "record" else Photo
    item = (
        await db.execute(
            select(model).where(
                model.id == item_id, model.user_id == user_id, model.is_deleted == 1
            )
        )
    ).scalar_one_or_none()
    if item is None:
        from app.common.exception import not_found

        raise not_found("回收站里没有这一项")
    await db.delete(item)
    if type == "record":
        from app.models.orm import RecordLink, RecordTag
        from sqlalchemy import delete as sql_delete

        await db.execute(sql_delete(RecordTag).where(RecordTag.record_id == item_id))
        await db.execute(sql_delete(RecordLink).where(RecordLink.record_id == item_id))
    await db.commit()
    return ok(None)
