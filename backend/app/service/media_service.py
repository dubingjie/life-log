from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception import BizException, not_found, param_error
from app.models.orm import MediaCollection, Quote, Record, SettingsModel
from app.models.schema import MediaIn, MediaUpdate, QuoteIn

_FINISH_VERB = {"movie": "看完了", "drama": "追完了", "music": "听完了", "book": "读完了"}


async def _maybe_auto_record(db: AsyncSession, user_id: int, media: MediaCollection) -> None:
    """状态变为已完成时，若开启了「看完自动留记录」则在时间线留一条一句话记录。"""
    if media.status != 2:
        return
    enabled = (
        await db.execute(
            select(SettingsModel.auto_media_record).where(SettingsModel.user_id == user_id)
        )
    ).scalar_one_or_none()
    if enabled is not None and not enabled:
        return
    verb = _FINISH_VERB.get(media.type, "看完了")
    title = f"{verb}《{media.title}》"
    exists = (
        await db.execute(
            select(func.count()).select_from(Record).where(
                Record.user_id == user_id,
                Record.record_type == 1,
                Record.title == title,
                Record.is_deleted == 0,
            )
        )
    ).scalar_one()
    if exists:
        return
    stars = "★" * media.rating if media.rating else ""
    finish = media.finish_at.isoformat() if media.finish_at else date.today().isoformat()
    content_lines = [f"{verb}《{media.title}》"]
    if media.creator:
        content_lines.append(f"—— {media.creator}")
    if stars:
        content_lines.append(stars)
    if media.remark:
        content_lines.append(f"> {media.remark}")
    db.add(
        Record(
            user_id=user_id,
            record_type=1,
            title=title,
            content="\n".join(content_lines),
            created_at=datetime.strptime(f"{finish} 21:00:00", "%Y-%m-%d %H:%M:%S"),
        )
    )


def _serialize(media: MediaCollection) -> dict:
    return {
        "id": media.id,
        "type": media.type,
        "title": media.title,
        "creator": media.creator or "",
        "cover_path": media.cover_path or "",
        "status": media.status,
        "rating": media.rating,
        "remark": media.remark or "",
        "finish_at": media.finish_at.isoformat() if media.finish_at else None,
        "created_at": media.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


def _parse_date(value: str | None, field: str = "日期") -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise param_error(f"{field}格式应为 YYYY-MM-DD")


async def list_media(
    db: AsyncSession, user_id: int, *, type_: str | None, status: int | None, page: int, page_size: int
) -> dict:
    stmt = select(MediaCollection).where(
        MediaCollection.user_id == user_id, MediaCollection.is_deleted == 0
    )
    if type_:
        stmt = stmt.where(MediaCollection.type == type_)
    if status is not None:
        stmt = stmt.where(MediaCollection.status == status)
    stmt = stmt.order_by(MediaCollection.created_at.desc(), MediaCollection.id.desc())
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    items = (
        (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    )
    return {
        "list": [_serialize(m) for m in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


async def _get_owned(db: AsyncSession, user_id: int, media_id: int) -> MediaCollection:
    media = (
        await db.execute(
            select(MediaCollection).where(
                MediaCollection.id == media_id,
                MediaCollection.user_id == user_id,
                MediaCollection.is_deleted == 0,
            )
        )
    ).scalar_one_or_none()
    if media is None:
        raise not_found("收藏不存在")
    return media


async def create_media(db: AsyncSession, user_id: int, payload: MediaIn) -> dict:
    media = MediaCollection(
        user_id=user_id,
        type=payload.type,
        title=payload.title,
        creator=payload.creator,
        cover_path=payload.cover_path,
        status=payload.status,
        rating=payload.rating,
        remark=payload.remark,
        finish_at=_parse_date(payload.finish_at) or (date.today() if payload.status == 2 else None),
    )
    db.add(media)
    await db.flush()
    await _maybe_auto_record(db, user_id, media)
    await db.commit()
    return {"id": media.id}


async def update_media(db: AsyncSession, user_id: int, media_id: int, payload: MediaUpdate) -> dict:
    media = await _get_owned(db, user_id, media_id)
    data = payload.model_dump(exclude_unset=True)
    if "finish_at" in data:
        media.finish_at = _parse_date(data.pop("finish_at"))
    for field, value in data.items():
        setattr(media, field, value)
    # 改为已完成时自动补完成日期
    if media.status == 2 and media.finish_at is None:
        media.finish_at = date.today()
    await _maybe_auto_record(db, user_id, media)
    await db.commit()
    return {"id": media.id}


async def delete_media(db: AsyncSession, user_id: int, media_id: int) -> None:
    media = await _get_owned(db, user_id, media_id)
    media.is_deleted = 1
    await db.commit()


# ---------- 摘抄 ----------

def _serialize_quote(quote: Quote, media: MediaCollection | None) -> dict:
    return {
        "id": quote.id,
        "media_id": quote.media_id,
        "media_title": media.title if media else "",
        "media_type": media.type if media else "",
        "content": quote.content,
        "position": quote.position or "",
        "created_at": quote.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


async def list_quotes(
    db: AsyncSession, user_id: int, *, media_id: int | None, page: int, page_size: int
) -> dict:
    stmt = select(Quote).where(Quote.user_id == user_id, Quote.is_deleted == 0)
    if media_id:
        stmt = stmt.where(Quote.media_id == media_id)
    stmt = stmt.order_by(Quote.created_at.desc(), Quote.id.desc())
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    quotes = (
        (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    )
    media_ids = {q.media_id for q in quotes}
    medias = {}
    if media_ids:
        rows = (
            (
                await db.execute(
                    select(MediaCollection).where(MediaCollection.id.in_(media_ids))
                )
            )
            .scalars()
            .all()
        )
        medias = {m.id: m for m in rows}
    return {
        "list": [_serialize_quote(q, medias.get(q.media_id)) for q in quotes],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


async def create_quote(db: AsyncSession, user_id: int, payload: QuoteIn) -> dict:
    media = (
        await db.execute(
            select(MediaCollection).where(
                MediaCollection.id == payload.media_id,
                MediaCollection.user_id == user_id,
                MediaCollection.is_deleted == 0,
            )
        )
    ).scalar_one_or_none()
    if media is None:
        raise not_found("收藏条目不存在")
    quote = Quote(
        user_id=user_id, media_id=payload.media_id, content=payload.content, position=payload.position
    )
    db.add(quote)
    await db.commit()
    return {"id": quote.id}


async def delete_quote(db: AsyncSession, user_id: int, quote_id: int) -> None:
    quote = (
        await db.execute(
            select(Quote).where(
                Quote.id == quote_id, Quote.user_id == user_id, Quote.is_deleted == 0
            )
        )
    ).scalar_one_or_none()
    if quote is None:
        raise not_found("摘抄不存在")
    quote.is_deleted = 1
    await db.commit()
