from collections import Counter
from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception import BizException, not_found, param_error
from app.models.orm import Achievement, EmotionRecord, RecordLink, Wish
from app.models.schema import AchievementIn, EmotionIn, WishIn, WishUpdate

EMOTIONS = ("很好", "愉快", "平静", "疲惫", "低落", "复杂", "开心")


def _parse_date(value: str | None, field: str = "日期") -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise param_error(f"{field}格式应为 YYYY-MM-DD")


# ---------- 愿望 ----------

async def list_wishes(db: AsyncSession, user_id: int, status: int | None) -> dict:
    stmt = select(Wish).where(Wish.user_id == user_id, Wish.is_deleted == 0)
    if status is not None:
        stmt = stmt.where(Wish.status == status)
    stmt = stmt.order_by(Wish.status.asc(), Wish.created_at.desc())
    wishes = ((await db.execute(stmt)).scalars().all())

    counts = {}
    if wishes:
        rows = (
            await db.execute(
                select(RecordLink.target_id, func.count())
                .where(RecordLink.user_id == user_id, RecordLink.target_type == "wish")
                .group_by(RecordLink.target_id)
            )
        ).all()
        counts = {tid: c for tid, c in rows}

    return {
        "list": [
            {
                "id": w.id,
                "title": w.title,
                "content": w.content or "",
                "status": w.status,
                "progress": w.progress,
                "shelve_reason": w.shelve_reason or "",
                "expect_finish_at": w.expect_finish_at.isoformat() if w.expect_finish_at else None,
                "finish_at": w.finish_at.isoformat() if w.finish_at else None,
                "related_record_count": counts.get(w.id, 0),
            }
            for w in wishes
        ],
        "total": len(wishes),
    }


async def create_wish(db: AsyncSession, user_id: int, payload: WishIn) -> dict:
    if payload.status == 3 and not (payload.shelve_reason or "").strip():
        raise param_error("搁置的愿望要写一下原因，这也是记录的一部分")
    wish = Wish(
        user_id=user_id,
        title=payload.title,
        content=payload.content,
        status=payload.status,
        progress=payload.progress,
        shelve_reason=payload.shelve_reason,
        expect_finish_at=_parse_date(payload.expect_finish_at),
        finish_at=date.today() if payload.status == 2 else None,
    )
    db.add(wish)
    await db.commit()
    return {"id": wish.id}


async def update_wish(db: AsyncSession, user_id: int, wish_id: int, payload: WishUpdate) -> dict:
    wish = (
        await db.execute(
            select(Wish).where(
                Wish.id == wish_id, Wish.user_id == user_id, Wish.is_deleted == 0
            )
        )
    ).scalar_one_or_none()
    if wish is None:
        raise not_found("愿望不存在")
    data = payload.model_dump(exclude_unset=True)

    new_status = data.get("status", wish.status)
    new_reason = data.get("shelve_reason", wish.shelve_reason or "")
    if new_status == 3 and not new_reason.strip():
        raise param_error("搁置的愿望要写一下原因，这也是记录的一部分")

    for date_field in ("expect_finish_at", "finish_at"):
        if date_field in data:
            setattr(wish, date_field, _parse_date(data.pop(date_field)))
    for field, value in data.items():
        setattr(wish, field, value)
    if new_status == 2 and wish.finish_at is None:
        wish.finish_at = date.today()
    await db.commit()
    return {"id": wish.id}


async def delete_wish(db: AsyncSession, user_id: int, wish_id: int) -> None:
    wish = (
        await db.execute(
            select(Wish).where(Wish.id == wish_id, Wish.user_id == user_id, Wish.is_deleted == 0)
        )
    ).scalar_one_or_none()
    if wish is None:
        raise not_found("愿望不存在")
    wish.is_deleted = 1
    await db.commit()


# ---------- 成就 ----------

def _serialize_achievement(a: Achievement) -> dict:
    return {
        "id": a.id,
        "title": a.title,
        "remark": a.remark or "",
        "wish_id": a.wish_id,
        "finish_at": a.finish_at.isoformat() if a.finish_at else None,
        "is_pinned": bool(a.is_pinned),
        "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


async def list_achievements(db: AsyncSession, user_id: int, page: int, page_size: int) -> dict:
    stmt = (
        select(Achievement)
        .where(Achievement.user_id == user_id, Achievement.is_deleted == 0)
        .order_by(
            Achievement.finish_at.is_(None).asc(),
            Achievement.finish_at.desc(),
            Achievement.id.desc(),
        )
    )
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    items = (
        (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    )
    return {
        "list": [_serialize_achievement(a) for a in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


async def create_achievement(db: AsyncSession, user_id: int, payload: AchievementIn) -> dict:
    achievement = Achievement(
        user_id=user_id,
        title=payload.title,
        remark=payload.remark,
        wish_id=payload.wish_id,
        finish_at=_parse_date(payload.finish_at) or date.today(),
        is_pinned=1 if payload.is_pinned else 0,
    )
    db.add(achievement)
    await db.flush()
    await _enforce_pin_limit(db, user_id)
    await db.commit()
    return {"id": achievement.id}


async def update_achievement(
    db: AsyncSession, user_id: int, achievement_id: int, payload: AchievementIn
) -> dict:
    achievement = (
        await db.execute(
            select(Achievement).where(
                Achievement.id == achievement_id,
                Achievement.user_id == user_id,
                Achievement.is_deleted == 0,
            )
        )
    ).scalar_one_or_none()
    if achievement is None:
        raise not_found("成就不存在")
    achievement.title = payload.title
    achievement.remark = payload.remark
    achievement.wish_id = payload.wish_id
    achievement.finish_at = _parse_date(payload.finish_at) or achievement.finish_at
    achievement.is_pinned = 1 if payload.is_pinned else 0
    await db.flush()
    await _enforce_pin_limit(db, user_id)
    await db.commit()
    return {"id": achievement.id}


async def delete_achievement(db: AsyncSession, user_id: int, achievement_id: int) -> None:
    achievement = (
        await db.execute(
            select(Achievement).where(
                Achievement.id == achievement_id,
                Achievement.user_id == user_id,
                Achievement.is_deleted == 0,
            )
        )
    ).scalar_one_or_none()
    if achievement is None:
        raise not_found("成就不存在")
    achievement.is_deleted = 1
    await db.commit()


async def _enforce_pin_limit(db: AsyncSession, user_id: int, limit: int = 3) -> None:
    """首页最多展示 3 条置顶成就，超出时取消最早那条。"""
    pinned = (
        (
            await db.execute(
                select(Achievement)
                .where(
                    Achievement.user_id == user_id,
                    Achievement.is_deleted == 0,
                    Achievement.is_pinned == 1,
                )
                .order_by(Achievement.created_at.asc())
            )
        )
        .scalars()
        .all()
    )
    for extra in pinned[: max(len(pinned) - limit, 0)]:
        extra.is_pinned = 0


# ---------- 情绪 ----------

async def upsert_emotion(db: AsyncSession, user_id: int, payload: EmotionIn) -> dict:
    if payload.emotion not in EMOTIONS:
        raise param_error("情绪取值不在范围内")
    record_date = _parse_date(payload.record_date, "record_date")
    if record_date is None:
        raise param_error("record_date 不能为空")

    # 同一天同一来源只保留最新一条
    existing = (
        await db.execute(
            select(EmotionRecord).where(
                EmotionRecord.user_id == user_id,
                EmotionRecord.record_date == record_date,
                EmotionRecord.is_deleted == 0,
                EmotionRecord.record_id.isnot(None) if payload.record_id else EmotionRecord.record_id.is_(None),
            )
        )
    ).scalar_one_or_none()
    if payload.record_id:
        existing = (
            await db.execute(
                select(EmotionRecord).where(
                    EmotionRecord.user_id == user_id,
                    EmotionRecord.record_date == record_date,
                    EmotionRecord.record_id == payload.record_id,
                    EmotionRecord.is_deleted == 0,
                )
            )
        ).scalar_one_or_none()

    if existing:
        existing.emotion = payload.emotion
        existing.remark = payload.remark
        await db.commit()
        return {"id": existing.id}

    row = EmotionRecord(
        user_id=user_id,
        emotion=payload.emotion,
        remark=payload.remark,
        record_date=record_date,
        record_id=payload.record_id,
    )
    db.add(row)
    await db.commit()
    return {"id": row.id}


async def list_emotions(
    db: AsyncSession, user_id: int, start_date: str = "", end_date: str = ""
) -> dict:
    stmt = select(EmotionRecord).where(
        EmotionRecord.user_id == user_id, EmotionRecord.is_deleted == 0
    )
    if start_date:
        stmt = stmt.where(EmotionRecord.record_date >= _parse_date(start_date, "start_date"))
    if end_date:
        stmt = stmt.where(EmotionRecord.record_date <= _parse_date(end_date, "end_date"))
    stmt = stmt.order_by(EmotionRecord.record_date.desc())
    rows = ((await db.execute(stmt)).scalars().all())
    return {
        "list": [
            {
                "id": r.id,
                "emotion": r.emotion,
                "remark": r.remark or "",
                "record_date": r.record_date.isoformat(),
                "record_id": r.record_id,
            }
            for r in rows
        ]
    }


async def emotion_summary(db: AsyncSession, user_id: int, year: int) -> dict:
    rows = (
        (
            await db.execute(
                select(EmotionRecord).where(
                    EmotionRecord.user_id == user_id,
                    EmotionRecord.is_deleted == 0,
                    EmotionRecord.record_date >= date(year, 1, 1),
                    EmotionRecord.record_date < date(year + 1, 1, 1),
                )
            )
        )
        .scalars()
        .all()
    )

    # 每日主导情绪
    by_day: dict[str, Counter] = {}
    for r in rows:
        by_day.setdefault(r.record_date.isoformat(), Counter())[r.emotion] += 1
    days = [
        {"date": d, "emotion": counter.most_common(1)[0][0], "count": sum(counter.values())}
        for d, counter in sorted(by_day.items())
    ]

    # 每月主导情绪
    by_month: dict[int, Counter] = {}
    for r in rows:
        by_month.setdefault(r.record_date.month, Counter())[r.emotion] += 1
    monthly = [
        {
            "month": m,
            "dominant_emotion": counter.most_common(1)[0][0],
            "count": sum(counter.values()),
        }
        for m, counter in sorted(by_month.items())
    ]

    total_counter = Counter()
    for r in rows:
        total_counter[r.emotion] += 1
    if total_counter:
        top, top_days = total_counter.most_common(1)[0]
        summary_text = f"这一年你记录最多的心情是{top}，共 {top_days} 天。"
    else:
        summary_text = "这一年还没有情绪记录，从今天开始打卡吧。"

    return {"year": year, "days": days, "monthly": monthly, "summary_text": summary_text}
