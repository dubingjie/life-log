from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import session_expire_at
from app.common.exception import BizException
from app.common.security import new_session_id, verify_password
from app.models.orm import Session as SessionRow
from app.models.orm import User

_MAX_FAILS = 5
_LOCK_SECONDS = 600  # 10 分钟

# 登录失败计数：单实例内存即可，重启清零
_fails: dict[str, list[float]] = {}


def _key(username: str, ip: str) -> str:
    return f"{username}|{ip}"


def _prune(username: str, ip: str) -> list[float]:
    now = datetime.now().timestamp()
    items = [t for t in _fails.get(_key(username, ip), []) if now - t < _LOCK_SECONDS]
    _fails[_key(username, ip)] = items
    return items


def assert_not_locked(username: str, ip: str) -> None:
    if len(_prune(username, ip)) >= _MAX_FAILS:
        code, http = 42901, 429
        raise BizException(code, "稍后再来，喝口水", http)


def record_fail(username: str, ip: str) -> None:
    _prune(username, ip).append(datetime.now().timestamp())


def clear_fails(username: str, ip: str) -> None:
    _fails.pop(_key(username, ip), None)


async def login(
    db: AsyncSession, username: str, password: str, ip: str, user_agent: str
) -> tuple[User, str]:
    """校验账号密码，成功则创建会话，返回 (user, session_id)。

    失败不区分「用户不存在」和「密码错」，避免泄露信息。
    """
    from sqlalchemy import select

    assert_not_locked(username, ip)

    user = (
        await db.execute(
            select(User).where(User.username == username, User.is_deleted == 0)
        )
    ).scalar_one_or_none()

    if user is None or not verify_password(password, user.password_hash):
        record_fail(username, ip)
        raise BizException(40101, "账号或密码不对，再试一次", 401)

    clear_fails(username, ip)

    sid = new_session_id()
    db.add(
        SessionRow(
            session_id=sid,
            user_id=user.id,
            expire_at=session_expire_at(),
            user_agent=user_agent[:512],
            ip=ip,
        )
    )
    await db.commit()
    return user, sid


async def logout(db: AsyncSession, session_id: str) -> None:
    from sqlalchemy import delete

    await db.execute(delete(SessionRow).where(SessionRow.session_id == session_id))
    await db.commit()


async def get_user(db: AsyncSession, user_id: int) -> User | None:
    return await db.get(User, user_id)
