from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception import BizException, not_found, param_error
from app.common.storage import storage
from app.models.orm import Photo, Record, RecordLink, WorkProject
from app.models.schema import WorkIn, WorkUpdate


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        raise param_error("日期格式应为 YYYY-MM-DD")


def _serialize(work: WorkProject, cover: dict | None = None) -> dict:
    return {
        "id": work.id,
        "name": work.name,
        "intro": work.intro or "",
        "tech_stack": [t for t in (work.tech_stack or "").split(",") if t],
        "status": work.status,
        "cover": cover,
        "preview_url": work.preview_url or "",
        "repo_url": work.repo_url or "",
        "start_at": work.start_at.isoformat() if work.start_at else None,
        "finish_at": work.finish_at.isoformat() if work.finish_at else None,
        "sort": work.sort,
        "created_at": work.created_at.strftime("%Y-%m-%d %H:%M:%S"),
    }


async def _covers(db: AsyncSession, user_id: int, work_ids: list[int]) -> dict[int, dict]:
    rows = (
        await db.execute(
            select(WorkProject.id, Photo)
            .join(Photo, Photo.id == WorkProject.cover_photo_id)
            .where(WorkProject.id.in_(work_ids), WorkProject.user_id == user_id)
        )
    ).all()
    return {
        wid: {"id": p.id, "thumbnail_path": storage.url(p.thumbnail_path or p.original_path)}
        for wid, p in rows
    }


async def list_works(
    db: AsyncSession, user_id: int, *, status: int | None, page: int, page_size: int, order: str
) -> dict:
    stmt = select(WorkProject).where(WorkProject.user_id == user_id, WorkProject.is_deleted == 0)
    if status is not None:
        stmt = stmt.where(WorkProject.status == status)
    stmt = stmt.order_by(
        WorkProject.sort.asc() if order == "asc" else WorkProject.sort.desc(), WorkProject.id.asc()
    )
    total = (await db.execute(select(func.count()).select_from(stmt.subquery()))).scalar_one()
    works = (
        (await db.execute(stmt.offset((page - 1) * page_size).limit(page_size))).scalars().all()
    )
    covers = await _covers(db, user_id, [w.id for w in works])
    return {
        "list": [_serialize(w, covers.get(w.id)) for w in works],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


async def get_work(db: AsyncSession, user_id: int, work_id: int) -> dict:
    work = await _get_owned(db, user_id, work_id)
    covers = await _covers(db, user_id, [work.id])
    data = _serialize(work, covers.get(work.id))
    data["description"] = work.description or ""
    # 开发日志：record_link 反查
    links = (
        (
            await db.execute(
                select(RecordLink.record_id).where(
                    RecordLink.user_id == user_id,
                    RecordLink.target_type == "work",
                    RecordLink.target_id == work.id,
                )
            )
        )
        .scalars()
        .all()
    )
    related = []
    if links:
        records = (
            (
                await db.execute(
                    select(Record)
                    .where(
                        Record.id.in_(links),
                        Record.user_id == user_id,
                        Record.is_deleted == 0,
                        Record.is_draft == 0,
                    )
                    .order_by(Record.created_at.desc())
                    .limit(20)
                )
            )
            .scalars()
            .all()
        )
        from app.service.record_service import make_excerpt

        related = [
            {
                "id": r.id,
                "title": r.title,
                "excerpt": make_excerpt(r.content, 60),
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            }
            for r in records
        ]
    data["related_records"] = related
    return data


async def _get_owned(db: AsyncSession, user_id: int, work_id: int) -> WorkProject:
    work = (
        await db.execute(
            select(WorkProject).where(
                WorkProject.id == work_id, WorkProject.user_id == user_id, WorkProject.is_deleted == 0
            )
        )
    ).scalar_one_or_none()
    if work is None:
        raise not_found("作品不存在")
    return work


async def create_work(db: AsyncSession, user_id: int, payload: WorkIn) -> dict:
    work = WorkProject(
        user_id=user_id,
        name=payload.name,
        intro=payload.intro,
        description=payload.description,
        tech_stack=",".join(payload.tech_stack),
        status=payload.status,
        preview_url=payload.preview_url,
        repo_url=payload.repo_url,
        cover_photo_id=payload.cover_photo_id,
        start_at=_parse_date(payload.start_at),
        finish_at=_parse_date(payload.finish_at),
        sort=(await _max_sort(db, user_id)) + 1,
    )
    db.add(work)
    await db.commit()
    return {"id": work.id}


async def _max_sort(db: AsyncSession, user_id: int) -> int:
    return (
        await db.execute(
            select(func.coalesce(func.max(WorkProject.sort), 0)).where(
                WorkProject.user_id == user_id
            )
        )
    ).scalar_one()


async def update_work(db: AsyncSession, user_id: int, work_id: int, payload: WorkUpdate) -> dict:
    work = await _get_owned(db, user_id, work_id)
    data = payload.model_dump(exclude_unset=True)
    if "tech_stack" in data and data["tech_stack"] is not None:
        work.tech_stack = ",".join(data.pop("tech_stack"))
    for date_field in ("start_at", "finish_at"):
        if date_field in data:
            work.__setattr__(date_field, _parse_date(data.pop(date_field)))
    for field, value in data.items():
        if value is not None or field in ("cover_photo_id",):
            setattr(work, field, value)
    if work.status == 1 and work.finish_at is None:
        work.finish_at = date.today()
    await db.commit()
    return {"id": work.id}


async def delete_work(db: AsyncSession, user_id: int, work_id: int) -> None:
    work = await _get_owned(db, user_id, work_id)
    work.is_deleted = 1
    await db.commit()


async def sort_works(db: AsyncSession, user_id: int, items: list) -> None:
    for item in items:
        await db.execute(
            WorkProject.__table__.update()
            .where(WorkProject.id == item.id, WorkProject.user_id == user_id)
            .values(sort=item.sort)
        )
    await db.commit()
