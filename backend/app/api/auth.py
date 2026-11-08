from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.exception import not_found
from app.common.response import ok
from app.config import settings
from app.database import get_db
from app.models.schema import LoginIn
from app.service import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


def _set_session_cookie(response: Response, session_id: str) -> None:
    response.set_cookie(
        key=settings.cookie_name,
        value=session_id,
        max_age=settings.session_days * 86400,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )


@router.post("/login")
async def login(
    payload: LoginIn, request: Request, response: Response, db: AsyncSession = Depends(get_db)
):
    ip = request.headers.get("x-real-ip") or (request.client.host if request.client else "")
    user, sid = await auth_service.login(
        db,
        payload.username,
        payload.password,
        ip,
        request.headers.get("user-agent", ""),
    )
    _set_session_cookie(response, sid)
    return ok({"user": {"id": user.id, "username": user.username, "nickname": user.nickname}})


@router.post("/logout")
async def logout(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    sid = request.cookies.get(settings.cookie_name)
    if sid:
        await auth_service.logout(db, sid)
    response.delete_cookie(settings.cookie_name, path="/")
    return ok(None)


@router.get("/me")
async def me(user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    user = await auth_service.get_user(db, user_id)
    if user is None:
        raise not_found("用户不存在")
    return ok(
        {
            "id": user.id,
            "username": user.username,
            "nickname": user.nickname,
            "signature": user.signature,
        }
    )
