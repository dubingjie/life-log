from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.schema import AchievementIn, EmotionIn, WishIn, WishUpdate
from app.service import goal_service

router = APIRouter(tags=["goals"], dependencies=[Depends(get_current_user)])


# ---------- 愿望 ----------

@router.get("/wishes")
async def list_wishes(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    status: int | None = None,
):
    return ok(await goal_service.list_wishes(db, user_id, status))


@router.post("/wishes")
async def create_wish(
    payload: WishIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await goal_service.create_wish(db, user_id, payload))


@router.put("/wishes/{wish_id}")
async def update_wish(
    wish_id: int,
    payload: WishUpdate,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await goal_service.update_wish(db, user_id, wish_id, payload))


@router.delete("/wishes/{wish_id}")
async def delete_wish(
    wish_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await goal_service.delete_wish(db, user_id, wish_id)
    return ok(None)


# ---------- 成就 ----------

@router.get("/achievements")
async def list_achievements(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
):
    return ok(await goal_service.list_achievements(db, user_id, page, page_size))


@router.post("/achievements")
async def create_achievement(
    payload: AchievementIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await goal_service.create_achievement(db, user_id, payload))


@router.put("/achievements/{achievement_id}")
async def update_achievement(
    achievement_id: int,
    payload: AchievementIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await goal_service.update_achievement(db, user_id, achievement_id, payload))


@router.delete("/achievements/{achievement_id}")
async def delete_achievement(
    achievement_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await goal_service.delete_achievement(db, user_id, achievement_id)
    return ok(None)


# ---------- 情绪 ----------

@router.post("/emotions")
async def upsert_emotion(
    payload: EmotionIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await goal_service.upsert_emotion(db, user_id, payload))


@router.get("/emotions")
async def list_emotions(
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    start_date: str = "",
    end_date: str = "",
):
    return ok(await goal_service.list_emotions(db, user_id, start_date, end_date))


@router.get("/emotions/summary")
async def emotion_summary(
    year: int = Query(...),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await goal_service.emotion_summary(db, user_id, year))
