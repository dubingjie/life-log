import re
from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception import BizException, not_found, param_error
from app.common.storage import storage
from app.models.orm import Category, Photo, Record, RecordLink, RecordTag, Tag
from app.models.schema import MOODS, RecordIn, RecordUpdate

_MD_PATTERNS = [
    (re.compile(r"!\[[^\]]*\]\([^)]*\)"), " "),  # 图片
    (re.compile(r"\[([^\]]*)\]\([^)]*\)"), r"\1"),  # 链接保留文字
    (re.compile(r"[#>*`~\-+]"), " "),
    (re.compile(r"\s+"), " "),
]


def make_excerpt(content: str, limit: int = 100) -> str:
    """Markdown 转纯文本后截取，前后端统一用这一份摘要。"""
    text = content
    for pattern, repl in _MD_PATTERNS:
        text = pattern.sub(repl, text)
    text = text.strip()
    return text[:limit]


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt)
        except ValueError:
            continue
    raise param_error("created_at 格式应为 YYYY-MM-DD HH:mm:ss")


def _check_mood(mood: str) -> None:
    if mood and mood not in MOODS:
        raise param_error("mood 取值必须是：很好/愉快/平静/疲惫/低落/复杂")


async def _get_owned_record(db: AsyncSession, user_id: int, record_id: int) -> Record:
    rec = (
        await db.execute(
            select(Record).where(
                Record.id == record_id, Record.user_id == user_id, Record.is_deleted == 0
            )
        )
    ).scalar_one_or_none()
    if rec is None:
        raise not_found("记录不存在")
    return rec


async def _tags_of(db: AsyncSession, user_id: int, record_ids: list[int]) -> dict[int, list[dict]]:
    if not record_ids:
        return {}
    rows = (
        await db.execute(
            select(RecordTag.record_id, Tag.id, Tag.name)
            .join(Tag, Tag.id == RecordTag.tag_id)
            .where(
                RecordTag.user_id == user_id,
                RecordTag.record_id.in_(record_ids),
                Tag.is_deleted == 0,
            )
        )
    ).all()
    result: dict[int, list[dict]] = {}
    for record_id, tag_id, name in rows:
        result.setdefault(record_id, []).append({"id": tag_id, "name": name})
    return result


async def _photo_stats(
    db: AsyncSession, user_id: int, record_ids: list[int]
) -> tuple[dict[int, dict], dict[int, int]]:
    """返回 (cover_by_record, count_by_record)"""
    if not record_ids:
        return {}, {}
    photos = (
        await db.execute(
            select(Photo).where(
                Photo.user_id == user_id,
                Photo.record_id.in_(record_ids),
                Photo.is_deleted == 0,
            )
        )
    ).scalars().all()
    covers: dict[int, dict] = {}
    counts: dict[int, int] = {}
    for p in photos:
        counts[p.record_id] = counts.get(p.record_id, 0) + 1
        cur = covers.get(p.record_id)
        # 封面兜底：is_cover 优先，否则 sort 最小
        if cur is None or p.is_cover or (not cur["_cover"] and p.sort < cur["_sort"]):
            covers[p.record_id] = {
                "id": p.id,
                "thumbnail_path": storage.url(p.thumbnail_path or p.original_path),
                "_cover": p.is_cover,
                "_sort": p.sort,
            }
    for c in covers.values():
        c.pop("_cover", None)
        c.pop("_sort", None)
    return covers, counts


def _serialize_list_item(
    rec: Record,
    categories: dict[int, Category],
    tags_map: dict[int, list[dict]],
    covers: dict[int, dict],
    counts: dict[int, int],
) -> dict:
    cat = categories.get(rec.category_id)
    return {
        "id": rec.id,
        "record_type": rec.record_type,
        "title": rec.title,
        "excerpt": make_excerpt(rec.content),
        "mood": rec.mood,
        "location": rec.location,
        "category": {"id": cat.id, "name": cat.name, "color": cat.color} if cat else None,
        "tags": tags_map.get(rec.id, []),
        "cover": covers.get(rec.id),
        "photo_count": counts.get(rec.id, 0),
        "is_pinned": bool(rec.is_pinned),
        "is_draft": bool(rec.is_draft),
        "created_at": rec.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


async def list_records(
    db: AsyncSession,
    user_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
    category_id: int | None = None,
    tag_id: int | None = None,
    mood: str = "",
    record_type: int | None = None,
    start_date: str = "",
    end_date: str = "",
    has_photo: bool | None = None,
    has_text: bool | None = None,
    is_draft: bool = False,
    include_note: bool = False,
    order: str = "desc",
    keyword: str = "",
) -> dict:
    stmt = select(Record).where(
        Record.user_id == user_id,
        Record.is_deleted == 0,
        Record.is_draft == (1 if is_draft else 0),
    )
    if not include_note:
        stmt = stmt.where(Record.record_type != 2)
    if category_id:
        stmt = stmt.where(Record.category_id == category_id)
    if mood:
        stmt = stmt.where(Record.mood == mood)
    if record_type is not None:
        stmt = stmt.where(Record.record_type == record_type)
    if start_date:
        stmt = stmt.where(Record.created_at >= _parse_dt(start_date) or start_date)
    if end_date:
        end = _parse_dt(end_date + " 23:59:59" if len(end_date) == 10 else end_date)
        stmt = stmt.where(Record.created_at <= end)
    if tag_id:
        stmt = stmt.where(
            Record.id.in_(
                select(RecordTag.record_id).where(
                    RecordTag.user_id == user_id, RecordTag.tag_id == tag_id
                )
            )
        )
    if has_photo is True:
        stmt = stmt.where(
            Record.id.in_(
                select(Photo.record_id).where(
                    Photo.user_id == user_id, Photo.is_deleted == 0, Photo.record_id.isnot(None)
                )
            )
        )
    elif has_photo is False:
        stmt = stmt.where(
            Record.id.notin_(
                select(Photo.record_id).where(
                    Photo.user_id == user_id, Photo.is_deleted == 0, Photo.record_id.isnot(None)
                )
            )
        )
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(or_(Record.title.like(like), Record.content.like(like)))
    if has_text is True:
        stmt = stmt.where(func.char_length(func.trim(Record.content)) > 0)
    elif has_text is False:
        stmt = stmt.where(func.char_length(func.trim(Record.content)) == 0)

    if is_draft:
        stmt = stmt.order_by(Record.updated_at.desc())
    else:
        stmt = stmt.order_by(
            Record.is_pinned.desc(),
            Record.created_at.asc() if order == "asc" else Record.created_at.desc(),
            Record.id.desc(),
        )

    page = max(page, 1)
    page_size = min(max(page_size, 1), 100)
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    records = (
        (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    )

    ids = [r.id for r in records]
    cat_ids = {r.category_id for r in records if r.category_id}
    categories = {}
    if cat_ids:
        cats = (
            (await db.execute(select(Category).where(Category.id.in_(cat_ids)))).scalars().all()
        )
        categories = {c.id: c for c in cats}
    tags_map = await _tags_of(db, user_id, ids)
    covers, counts = await _photo_stats(db, user_id, ids)

    return {
        "list": [_serialize_list_item(r, categories, tags_map, covers, counts) for r in records],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


async def get_record_detail(db: AsyncSession, user_id: int, record_id: int) -> dict:
    rec = await _get_owned_record(db, user_id, record_id)

    cat = None
    if rec.category_id:
        cat = await db.get(Category, rec.category_id)

    tags_map = await _tags_of(db, user_id, [rec.id])

    photos = (
        (
            await db.execute(
                select(Photo)
                .where(
                    Photo.record_id == rec.id, Photo.user_id == user_id, Photo.is_deleted == 0
                )
                .order_by(Photo.sort.asc(), Photo.id.asc())
            )
        )
        .scalars()
        .all()
    )

    links = (
        (
            await db.execute(
                select(RecordLink).where(
                    RecordLink.record_id == rec.id, RecordLink.user_id == user_id
                )
            )
        )
        .scalars()
        .all()
    )
    link_items = []
    for link in links:
        title = ""
        if link.target_type == "wish":
            from app.models.orm import Wish

            row = await db.get(Wish, link.target_id)
            title = row.title if row else ""
        elif link.target_type == "work":
            from app.models.orm import WorkProject

            row = await db.get(WorkProject, link.target_id)
            title = row.name if row else ""
        link_items.append(
            {"target_type": link.target_type, "target_id": link.target_id, "title": title}
        )

    base = and_(
        Record.user_id == user_id,
        Record.is_deleted == 0,
        Record.is_draft == 0,
        Record.record_type != 2,
    )
    prev_row = (
        await db.execute(
            select(Record.id)
            .where(
                base,
                or_(
                    Record.created_at < rec.created_at,
                    and_(Record.created_at == rec.created_at, Record.id < rec.id),
                ),
            )
            .order_by(Record.created_at.desc(), Record.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    next_row = (
        await db.execute(
            select(Record.id)
            .where(
                base,
                or_(
                    Record.created_at > rec.created_at,
                    and_(Record.created_at == rec.created_at, Record.id > rec.id),
                ),
            )
            .order_by(Record.created_at.asc(), Record.id.asc())
            .limit(1)
        )
    ).scalar_one_or_none()

    return {
        "id": rec.id,
        "record_type": rec.record_type,
        "title": rec.title,
        "content": rec.content,
        "content_format": "markdown",
        "mood": rec.mood,
        "location": rec.location,
        "category": {"id": cat.id, "name": cat.name, "color": cat.color} if cat else None,
        "tags": tags_map.get(rec.id, []),
        "photos": [
            {
                "id": p.id,
                "original_path": storage.url(p.original_path),
                "medium_path": storage.url(p.medium_path or p.original_path),
                "processed_path": storage.url(p.processed_path),
                "thumbnail_path": storage.url(p.thumbnail_path or p.original_path),
                "width": p.width,
                "height": p.height,
                "sort": p.sort,
                "is_cover": bool(p.is_cover),
            }
            for p in photos
        ],
        "links": link_items,
        "is_draft": bool(rec.is_draft),
        "is_pinned": bool(rec.is_pinned),
        "visibility": rec.visibility,
        "created_at": rec.created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": rec.updated_at.strftime("%Y-%m-%d %H:%M:%S"),
        "prev_id": prev_row,
        "next_id": next_row,
    }


async def _sync_tags(db: AsyncSession, user_id: int, record: Record, tag_ids: list[int], new_tags: list[str]) -> None:
    from sqlalchemy import delete

    await db.execute(delete(RecordTag).where(RecordTag.record_id == record.id))

    ids: set[int] = set()
    if tag_ids:
        rows = (
            (
                await db.execute(
                    select(Tag.id).where(
                        Tag.id.in_(tag_ids), Tag.user_id == user_id, Tag.is_deleted == 0
                    )
                )
            )
            .scalars()
            .all()
        )
        ids.update(rows)
    for name in new_tags:
        name = name.strip()[:50]
        if not name:
            continue
        existing = (
            (
                await db.execute(
                    select(Tag).where(
                        Tag.user_id == user_id, Tag.name == name, Tag.is_deleted == 0
                    )
                )
            )
            .scalar_one_or_none()
        )
        if existing is None:
            existing = Tag(user_id=user_id, name=name)
            db.add(existing)
            await db.flush()
        ids.add(existing.id)

    for tag_id in ids:
        db.add(RecordTag(user_id=user_id, record_id=record.id, tag_id=tag_id))


async def _sync_photos(db: AsyncSession, user_id: int, record: Record, photo_ids: list[int]) -> None:
    if not photo_ids:
        return
    photos = (
        (
            await db.execute(
                select(Photo).where(
                    Photo.id.in_(photo_ids), Photo.user_id == user_id, Photo.is_deleted == 0
                )
            )
        )
        .scalars()
        .all()
    )
    has_cover = (
        (
            await db.execute(
                select(func.count())
                .select_from(Photo)
                .where(
                    Photo.record_id == record.id, Photo.is_cover == 1, Photo.is_deleted == 0
                )
            )
        )
        .scalar_one()
        > 0
    )
    for i, p in enumerate(photos):
        p.record_id = record.id
        if not has_cover and i == 0:
            p.is_cover = 1


async def _sync_links(db: AsyncSession, user_id: int, record: Record, links: list) -> None:
    from sqlalchemy import delete

    await db.execute(delete(RecordLink).where(RecordLink.record_id == record.id))
    seen = set()
    for link in links:
        key = (link.target_type, link.target_id)
        if key in seen:
            continue
        seen.add(key)
        db.add(
            RecordLink(
                user_id=user_id,
                record_id=record.id,
                target_type=link.target_type,
                target_id=link.target_id,
            )
        )


async def create_record(db: AsyncSession, user_id: int, payload: RecordIn) -> dict:
    _check_mood(payload.mood)
    if not payload.content.strip() and not payload.title.strip() and not payload.photo_ids:
        raise param_error("内容不能为空")
    if payload.record_type != 2 and payload.category_id is None:
        raise param_error("请选择分类")
    if payload.category_id is not None:
        cat = await db.get(Category, payload.category_id)
        if cat is None or cat.user_id != user_id or cat.is_deleted:
            raise param_error("分类不存在")

    rec = Record(
        user_id=user_id,
        record_type=payload.record_type,
        title=payload.title.strip(),
        content=payload.content,
        category_id=payload.category_id,
        mood=payload.mood,
        location=payload.location.strip(),
        is_pinned=1 if payload.is_pinned else 0,
        is_draft=1 if payload.is_draft else 0,
    )
    created = _parse_dt(payload.created_at)
    if created:
        rec.created_at = created
    db.add(rec)
    await db.flush()

    await _sync_tags(db, user_id, rec, payload.tag_ids, payload.new_tags)
    await _sync_photos(db, user_id, rec, payload.photo_ids)
    await _sync_links(db, user_id, rec, payload.links)
    await db.commit()
    await db.refresh(rec)
    return {"id": rec.id, "created_at": rec.created_at.strftime("%Y-%m-%d %H:%M:%S")}


async def update_record(db: AsyncSession, user_id: int, record_id: int, payload: RecordUpdate) -> dict:
    rec = await _get_owned_record(db, user_id, record_id)
    data = payload.model_dump(exclude_unset=True)

    if "mood" in data:
        _check_mood(data["mood"] or "")
    simple_fields = [
        "record_type", "title", "content", "category_id", "mood", "location",
    ]
    for field in simple_fields:
        if field in data:
            setattr(rec, field, data[field])
    if "is_pinned" in data:
        rec.is_pinned = 1 if data["is_pinned"] else 0
    if "is_draft" in data:
        rec.is_draft = 1 if data["is_draft"] else 0
    if "created_at" in data and data["created_at"]:
        rec.created_at = _parse_dt(data["created_at"])

    if "tag_ids" in data or "new_tags" in data:
        await _sync_tags(db, user_id, rec, data.get("tag_ids") or [], data.get("new_tags") or [])
    if "photo_ids" in data:
        await _sync_photos(db, user_id, rec, data["photo_ids"] or [])
    if "links" in data:
        await _sync_links(db, user_id, rec, data["links"] or [])
    await db.commit()
    await db.refresh(rec)
    return {"id": rec.id, "updated_at": rec.updated_at.strftime("%Y-%m-%d %H:%M:%S")}


async def delete_record(db: AsyncSession, user_id: int, record_id: int) -> None:
    rec = await _get_owned_record(db, user_id, record_id)
    rec.is_deleted = 1
    rec.deleted_at = datetime.now()
    await db.commit()


async def autosave(db: AsyncSession, user_id: int, payload) -> dict:
    """轻量自动保存：只写 title/content/updated_at，保证 8 秒一次也不拖性能。"""
    now = datetime.now()
    if payload.id:
        rec = (
            await db.execute(
                select(Record).where(
                    Record.id == payload.id,
                    Record.user_id == user_id,
                    Record.is_deleted == 0,
                )
            )
        ).scalar_one_or_none()
        if rec is None:
            raise not_found("草稿不存在")
        rec.title = payload.title
        rec.content = payload.content
    else:
        rec = Record(
            user_id=user_id,
            record_type=0,
            title=payload.title,
            content=payload.content,
            is_draft=1,
        )
        db.add(rec)
        await db.flush()
    rec.updated_at = now
    await db.commit()
    await db.refresh(rec)
    return {"id": rec.id, "saved_at": now.strftime("%Y-%m-%d %H:%M:%S")}
