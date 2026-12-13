from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.exception import param_error
from app.common.response import ok
from app.common.storage import storage
from app.database import get_db
from app.models.orm import Category, MediaCollection, Photo, Record, RecordTag, WorkProject
from app.service.record_service import make_excerpt

router = APIRouter(prefix="/search", tags=["search"], dependencies=[Depends(get_current_user)])


def _highlight(text: str, keyword: str, span: int = 30) -> str:
    plain = text or ""
    if not keyword:
        return plain[: span * 2]
    idx = plain.find(keyword)
    if idx < 0:
        return plain[: span * 2]
    start = max(idx - span, 0)
    end = min(idx + len(keyword) + span, len(plain))
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(plain) else ""
    segment = plain[start:end].replace(keyword, f"<em>{keyword}</em>")
    return f"{prefix}{segment}{suffix}"


@router.get("")
async def search(
    q: str = "",
    type: str = "record",
    category_id: int | None = None,
    tag_id: int | None = None,
    mood: str = "",
    start_date: str = "",
    end_date: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    keyword = q.strip()
    has_filter = any((category_id, tag_id, mood, start_date, end_date))
    if not keyword and not has_filter:
        raise param_error("请输入搜索关键词或选择筛选条件")
    like = f"%{keyword}%"
    items: list[dict] = []

    if type in ("record", "all"):
        stmt = select(Record).where(
            Record.user_id == user_id,
            Record.is_deleted == 0,
            Record.is_draft == 0,
            or_(Record.title.like(like), Record.content.like(like)),
        )
        if category_id:
            stmt = stmt.where(Record.category_id == category_id)
        if mood:
            stmt = stmt.where(Record.mood == mood)
        if tag_id:
            stmt = stmt.where(
                Record.id.in_(
                    select(RecordTag.record_id).where(
                        RecordTag.user_id == user_id, RecordTag.tag_id == tag_id
                    )
                )
            )
        if start_date:
            stmt = stmt.where(Record.created_at >= start_date)
        if end_date:
            stmt = stmt.where(Record.created_at <= end_date + " 23:59:59" if len(end_date) == 10 else end_date)
        records = (
            (await db.execute(stmt.order_by(Record.created_at.desc()).limit(50))).scalars().all()
        )
        cat_ids = {r.category_id for r in records if r.category_id}
        cats = {}
        if cat_ids:
            rows = (
                await db.execute(select(Category).where(Category.id.in_(cat_ids)))
            ).scalars().all()
            cats = {c.id: c for c in rows}
        # 封面缩略图
        covers = {}
        rec_ids = [r.id for r in records]
        if rec_ids:
            photos = (
                (
                    await db.execute(
                        select(Photo)
                        .where(
                            Photo.record_id.in_(rec_ids),
                            Photo.user_id == user_id,
                            Photo.is_deleted == 0,
                        )
                        .order_by(Photo.sort.asc())
                    )
                )
                .scalars()
                .all()
            )
            for p in photos:
                covers.setdefault(p.record_id, storage.url(p.thumbnail_path or p.original_path))
        for r in records:
            cat = cats.get(r.category_id)
            hit_text = r.title if keyword and keyword in r.title else make_excerpt(r.content, 200)
            items.append(
                {
                    "type": "record",
                    "id": r.id,
                    "title": r.title or make_excerpt(r.content, 24),
                    "highlight": _highlight(
                        hit_text if keyword and keyword in hit_text else make_excerpt(r.content, 200), keyword
                    ),
                    "thumbnail_path": covers.get(r.id),
                    "category": {"id": cat.id, "name": cat.name} if cat else None,
                    "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

    if keyword and type in ("work", "all"):
        works = (
            (
                await db.execute(
                    select(WorkProject).where(
                        WorkProject.user_id == user_id,
                        WorkProject.is_deleted == 0,
                        or_(
                            WorkProject.name.like(like),
                            WorkProject.intro.like(like),
                            WorkProject.description.like(like),
                        ),
                    ).limit(50)
                )
            )
            .scalars()
            .all()
        )
        for w in works:
            hit = w.name if keyword in w.name else (w.intro or "")
            items.append(
                {
                    "type": "work",
                    "id": w.id,
                    "title": w.name,
                    "highlight": _highlight(hit, keyword),
                    "thumbnail_path": None,
                    "category": None,
                    "created_at": w.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

    if keyword and type in ("media", "all"):
        medias = (
            (
                await db.execute(
                    select(MediaCollection).where(
                        MediaCollection.user_id == user_id,
                        MediaCollection.is_deleted == 0,
                        or_(
                            MediaCollection.title.like(like),
                            MediaCollection.creator.like(like),
                            MediaCollection.remark.like(like),
                        ),
                    ).limit(50)
                )
            )
            .scalars()
            .all()
        )
        for m in medias:
            hit = m.title if keyword in m.title else (m.remark or m.creator or "")
            items.append(
                {
                    "type": "media",
                    "id": m.id,
                    "title": m.title,
                    "highlight": _highlight(hit, keyword),
                    "thumbnail_path": m.cover_path or None,
                    "category": None,
                    "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

    if keyword and type in ("photo", "all"):
        photos = (
            (
                await db.execute(
                    select(Photo)
                    .where(
                        Photo.user_id == user_id,
                        Photo.is_deleted == 0,
                        Photo.file_name.like(like),
                    )
                    .order_by(Photo.created_at.desc())
                    .limit(50)
                )
            )
            .scalars()
            .all()
        )
        for p in photos:
            items.append(
                {
                    "type": "photo",
                    "id": p.id,
                    "title": p.file_name,
                    "highlight": _highlight(p.file_name, keyword),
                    "thumbnail_path": storage.url(p.thumbnail_path or p.original_path),
                    "category": None,
                    "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )

    total = len(items)
    start = (page - 1) * page_size
    return ok(
        {
            "list": items[start : start + page_size],
            "total": total,
            "page": page,
            "page_size": page_size,
            "has_more": start + page_size < total,
        }
    )
