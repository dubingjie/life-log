from fastapi import APIRouter, Depends
from sqlalchemy import delete as sql_delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.exception import BizException, not_found
from app.common.response import ok
from app.database import get_db
from app.models.orm import Category, Record
from app.models.schema import CategoryIn

router = APIRouter(
    prefix="/categories", tags=["categories"], dependencies=[Depends(get_current_user)]
)


@router.get("")
async def list_categories(
    user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    cats = (
        (
            await db.execute(
                select(Category)
                .where(Category.user_id == user_id, Category.is_deleted == 0)
                .order_by(Category.sort.asc(), Category.id.asc())
            )
        )
        .scalars()
        .all()
    )
    counts = (
        (
            await db.execute(
                select(Record.category_id, func.count())
                .where(
                    Record.user_id == user_id,
                    Record.is_deleted == 0,
                    Record.is_draft == 0,
                    Record.category_id.isnot(None),
                )
                .group_by(Record.category_id)
            )
        )
        .all()
    )
    count_map = {cid: cnt for cid, cnt in counts}
    return ok(
        {
            "list": [
                {
                    "id": c.id,
                    "name": c.name,
                    "color": c.color,
                    "sort": c.sort,
                    "record_count": count_map.get(c.id, 0),
                }
                for c in cats
            ]
        }
    )


@router.post("")
async def create_category(
    payload: CategoryIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cat = Category(user_id=user_id, name=payload.name, color=payload.color, sort=payload.sort)
    db.add(cat)
    await db.commit()
    return ok({"id": cat.id})


@router.put("/{category_id}")
async def update_category(
    category_id: int,
    payload: CategoryIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cat = await db.get(Category, category_id)
    if cat is None or cat.user_id != user_id or cat.is_deleted:
        raise not_found("分类不存在")
    cat.name = payload.name
    cat.color = payload.color
    cat.sort = payload.sort
    await db.commit()
    return ok({"id": cat.id})


@router.delete("/{category_id}")
async def delete_category(
    category_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    cat = await db.get(Category, category_id)
    if cat is None or cat.user_id != user_id or cat.is_deleted:
        raise not_found("分类不存在")
    count = (
        await db.execute(
            select(func.count())
            .select_from(Record)
            .where(
                Record.category_id == category_id,
                Record.user_id == user_id,
                Record.is_deleted == 0,
            )
        )
    ).scalar_one()
    if count:
        raise BizException(40901, f"该分类下还有 {count} 条记录，请先归到其他分类", 409)
    cat.is_deleted = 1
    await db.commit()
    return ok(None)
