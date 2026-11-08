from datetime import datetime, timedelta

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception import auth_error
from app.config import settings
from app.database import get_db
from app.models.orm import Session as SessionRow


async def get_current_user(
    request: Request, db: AsyncSession = Depends(get_db)
) -> int:
    """从 Cookie 解析会话，返回 user_id；未登录 / 过期一律 401。"""
    sid = request.cookies.get(settings.cookie_name)
    if not sid:
        raise auth_error()
    row = (
        await db.execute(select(SessionRow).where(SessionRow.session_id == sid))
    ).scalar_one_or_none()
    if row is None or row.expire_at < datetime.now():
        raise auth_error("会话已过期，请重新登录")
    request.state.user_id = row.user_id
    return row.user_id


def session_expire_at() -> datetime:
    return datetime.now() + timedelta(days=settings.session_days)
