from fastapi import APIRouter, Depends, Query
from sqlalchemy import extract, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.orm import Record

router = APIRouter(
    prefix="/dashboard", tags=["dashboard"], dependencies=[Depends(get_current_user)]
)


@router.get("/density")
async def density(
    year: int = Query(..., ge=1970, le=2100),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        (
            await db.execute(
                select(extract("month", Record.created_at).label("month"), func.count())
                .where(
                    Record.user_id == user_id,
                    Record.is_deleted == 0,
                    Record.is_draft == 0,
                    Record.record_type != 2,
                    extract("year", Record.created_at) == year,
                )
                .group_by(extract("month", Record.created_at))
            )
        )
        .all()
    )
    counts = {int(m): c for m, c in rows}
    max_count = max(counts.values(), default=0)

    def level(count: int) -> int:
        if count == 0 or max_count == 0:
            return 0
        ratio = count / max_count
        if ratio <= 0.25:
            return 1
        if ratio <= 0.5:
            return 2
        if ratio <= 0.75:
            return 3
        return 4

    return ok(
        {
            "year": year,
            "months": [
                {"month": m, "count": counts.get(m, 0), "level": level(counts.get(m, 0))}
                for m in range(1, 13)
            ],
            "max_count": max_count,
        }
    )


@router.get("/years")
async def years(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from app.common.storage import storage
    from app.models.orm import Photo

    rows = (
        (
            await db.execute(
                select(extract("year", Record.created_at).label("year"), func.count())
                .where(
                    Record.user_id == user_id,
                    Record.is_deleted == 0,
                    Record.is_draft == 0,
                    Record.record_type != 2,
                )
                .group_by(extract("year", Record.created_at))
                .order_by(extract("year", Record.created_at).desc())
            )
        )
        .all()
    )
    result = []
    for y, c in rows:
        year = int(y)
        # 当年最新一张照片做封面
        cover_row = (
            (
                await db.execute(
                    select(Photo)
                    .where(
                        Photo.user_id == user_id,
                        Photo.is_deleted == 0,
                        extract("year", Photo.created_at) == year,
                    )
                    .order_by(Photo.created_at.desc())
                    .limit(1)
                )
            )
            .scalar_one_or_none()
        )
        # 当年最近两条记录做注脚（带 ID，可直接跳转详情）
        title_rows = (
            (
                await db.execute(
                    select(Record.id, Record.title)
                    .where(
                        Record.user_id == user_id,
                        Record.is_deleted == 0,
                        Record.is_draft == 0,
                        Record.record_type != 2,
                        Record.title != "",
                        extract("year", Record.created_at) == year,
                    )
                    .order_by(Record.created_at.desc())
                    .limit(2)
                )
            )
            .all()
        )
        result.append(
            {
                "year": year,
                "count": c,
                "cover": storage.url(cover_row.thumbnail_path or cover_row.original_path)
                if cover_row
                else None,
                "titles": [{"id": r[0], "title": r[1]} for r in title_rows],
            }
        )
    return ok({"list": result})


@router.get("/summary")
async def summary(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from datetime import date, datetime, timedelta

    from sqlalchemy import select

    from app.common.storage import storage
    from app.models.orm import Achievement, EmotionRecord, Photo, SettingsModel, Wish, WorkProject
    from app.service.record_service import list_records

    async def count(model, *conds):
        return (
            await db.execute(
                select(func.count()).select_from(model).where(
                    model.user_id == user_id, model.is_deleted == 0, *conds
                )
            )
        ).scalar_one()

    record_count = await count(Record, Record.is_draft == 0, Record.record_type != 2)
    photo_count = await count(Photo)
    work_count = await count(WorkProject)
    achievement_count = await count(Achievement)

    # 连续记录天数：拉最近 60 天的日期在内存里算
    since = datetime.now() - timedelta(days=60)
    rows = (
        (
            await db.execute(
                select(Record.created_at).where(
                    Record.user_id == user_id,
                    Record.is_deleted == 0,
                    Record.is_draft == 0,
                    Record.created_at >= since,
                )
            )
        )
        .scalars()
        .all()
    )
    days = {r.date() for r in rows}
    continuous = 0
    cursor = date.today()
    if cursor not in days:
        cursor -= timedelta(days=1)  # 今天还没写，从昨天往回数
    while cursor in days:
        continuous += 1
        cursor -= timedelta(days=1)

    today = date.today()
    today_records = (
        await db.execute(
            select(func.count()).select_from(Record).where(
                Record.user_id == user_id,
                Record.is_deleted == 0,
                Record.is_draft == 0,
                func.date(Record.created_at) == today,
            )
        )
    ).scalar_one()
    today_photos = (
        await db.execute(
            select(func.count()).select_from(Photo).where(
                Photo.user_id == user_id,
                Photo.is_deleted == 0,
                func.date(Photo.created_at) == today,
            )
        )
    ).scalar_one()

    recent = await list_records(db, user_id, page=1, page_size=6, include_note=True)

    recent_photo_row = (
        (
            await db.execute(
                select(Photo)
                .where(Photo.user_id == user_id, Photo.is_deleted == 0)
                .order_by(Photo.created_at.desc())
                .limit(1)
            )
        )
        .scalar_one_or_none()
    )
    recent_photo = (
        {"id": recent_photo_row.id, "thumbnail_path": storage.url(recent_photo_row.thumbnail_path)}
        if recent_photo_row
        else None
    )

    ongoing_wishes = (
        (
            await db.execute(
                select(Wish)
                .where(Wish.user_id == user_id, Wish.is_deleted == 0, Wish.status == 1)
                .order_by(Wish.updated_at.desc())
                .limit(4)
            )
        )
        .scalars()
        .all()
    )

    settings_row = (
        await db.execute(select(SettingsModel.last_backup_at).where(SettingsModel.user_id == user_id))
    ).scalar_one_or_none()

    today_emotion_row = (
        (
            await db.execute(
                select(EmotionRecord)
                .where(
                    EmotionRecord.user_id == user_id,
                    EmotionRecord.is_deleted == 0,
                    EmotionRecord.record_date == today,
                )
                .order_by(EmotionRecord.updated_at.desc())
                .limit(1)
            )
        )
        .scalar_one_or_none()
    )

    return ok(
        {
            "record_count": record_count,
            "photo_count": photo_count,
            "work_count": work_count,
            "achievement_count": achievement_count,
            "continuous_days": continuous,
            "today": {"date": today.isoformat(), "record_count": today_records, "photo_count": today_photos},
            "recent_records": recent["list"],
            "recent_photo": recent_photo,
            "ongoing_wishes": [
                {"id": w.id, "title": w.title, "progress": w.progress} for w in ongoing_wishes
            ],
            "today_emotion": today_emotion_row.emotion if today_emotion_row else None,
            "last_backup_at": settings_row.strftime("%Y-%m-%d %H:%M:%S") if settings_row else None,
        }
    )
