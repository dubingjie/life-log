from typing import TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.response import page_result

ModelT = TypeVar("ModelT")


class BaseDAO:
    """统一查询封装：自动注入 user_id 与 is_deleted 过滤。

    业务代码不允许手写完整 WHERE 漏掉这两个条件。
    """

    def __init__(self, db: AsyncSession, user_id: int):
        self.db = db
        self.user_id = user_id

    def query(self, model: type[ModelT]) -> Select:
        stmt = select(model).where(model.user_id == self.user_id)
        if hasattr(model, "is_deleted"):
            stmt = stmt.where(model.is_deleted == 0)
        return stmt

    async def get(self, model: type[ModelT], obj_id: int) -> ModelT | None:
        stmt = self.query(model).where(model.id == obj_id)
        return (await self.db.execute(stmt)).scalar_one_or_none()

    async def paginate(self, stmt: Select, page: int, page_size: int) -> dict:
        page = max(page, 1)
        page_size = min(max(page_size, 1), 100)
        total = (
            await self.db.execute(select(func.count()).select_from(stmt.subquery()))
        ).scalar_one()
        rows = (
            await self.db.execute(stmt.offset((page - 1) * page_size).limit(page_size))
        ).scalars().all()
        return page_result(list(rows), total, page, page_size)["data"]
