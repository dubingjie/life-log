from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.exception import BizException, not_found
from app.common.response import ok
from app.database import get_db
from app.models.orm import Template

router = APIRouter(
    prefix="/templates", tags=["templates"], dependencies=[Depends(get_current_user)]
)

TEMPLATE_TYPES = ("polaroid", "film", "paper", "stamp", "sticker", "geometric")


class TemplateIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    type: str
    config: dict
    preview_path: str = ""


def _serialize(t: Template) -> dict:
    return {
        "id": t.id,
        "name": t.name,
        "type": t.type,
        "config": t.config,
        "preview_path": t.preview_path,
        "is_builtin": bool(t.is_builtin),
    }


@router.get("")
async def list_templates(
    user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    rows = (
        (
            await db.execute(
                select(Template).where(
                    Template.is_deleted == 0,
                    or_(Template.is_builtin == 1, Template.user_id == user_id),
                )
            )
        )
        .scalars()
        .all()
    )
    return ok({"list": [_serialize(t) for t in rows]})


@router.post("")
async def create_template(
    payload: TemplateIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if payload.type not in TEMPLATE_TYPES:
        raise BizException(40001, "模板类型不支持", 400)
    tpl = Template(
        user_id=user_id,
        name=payload.name,
        type=payload.type,
        config=payload.config,
        preview_path=payload.preview_path,
        is_builtin=0,
    )
    db.add(tpl)
    await db.commit()
    return ok({"id": tpl.id})


async def _get_owned(db: AsyncSession, user_id: int, tpl_id: int) -> Template:
    tpl = (
        await db.execute(
            select(Template).where(Template.id == tpl_id, Template.is_deleted == 0)
        )
    ).scalar_one_or_none()
    if tpl is None or tpl.user_id != user_id:
        raise not_found("模板不存在")
    if tpl.is_builtin:
        raise BizException(40301, "内置模板只读", 403)
    return tpl


@router.put("/{tpl_id}")
async def update_template(
    tpl_id: int,
    payload: TemplateIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    tpl = await _get_owned(db, user_id, tpl_id)
    tpl.name = payload.name
    tpl.type = payload.type
    tpl.config = payload.config
    tpl.preview_path = payload.preview_path
    await db.commit()
    return ok({"id": tpl.id})


@router.delete("/{tpl_id}")
async def delete_template(
    tpl_id: int,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    tpl = await _get_owned(db, user_id, tpl_id)
    tpl.is_deleted = 1
    await db.commit()
    return ok(None)
