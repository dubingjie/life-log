from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.orm import RecordTag, Tag

router = APIRouter(prefix="/tags", tags=["tags"], dependencies=[Depends(get_current_user)])


async def _tag_counts(db: AsyncSession, user_id: int) -> dict[int, int]:
    rows = (
        (
            await db.execute(
                select(RecordTag.tag_id, func.count())
                .where(RecordTag.user_id == user_id)
                .group_by(RecordTag.tag_id)
            )
        )
        .all()
    )
    return {tid: cnt for tid, cnt in rows}


@router.get("")
async def list_tags(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    tags = (
        (
            await db.execute(
                select(Tag)
                .where(Tag.user_id == user_id, Tag.is_deleted == 0)
                .order_by(Tag.name.asc())
            )
        )
        .scalars()
        .all()
    )
    counts = await _tag_counts(db, user_id)
    return ok(
        {"list": [{"id": t.id, "name": t.name, "count": counts.get(t.id, 0)} for t in tags]}
    )


@router.get("/cloud")
async def tag_cloud(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(50, ge=1, le=200),
):
    counts = await _tag_counts(db, user_id)
    if not counts:
        return ok({"list": []})
    tags = (
        (
            await db.execute(
                select(Tag).where(Tag.id.in_(counts.keys()), Tag.is_deleted == 0)
            )
        )
        .scalars()
        .all()
    )
    items = sorted(
        ({"id": t.id, "name": t.name, "count": counts[t.id]} for t in tags),
        key=lambda x: x["count"],
        reverse=True,
    )[:limit]
    return ok({"list": items})
