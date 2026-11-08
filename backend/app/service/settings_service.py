import json
import re
import zipfile
from datetime import datetime
from io import BytesIO
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.exception import param_error
from app.common.security import hash_password
from app.config import settings
from app.models.orm import (
    Achievement,
    Category,
    EmotionRecord,
    MediaCollection,
    Photo,
    Quote,
    Record,
    RecordLink,
    RecordTag,
    SettingsModel,
    Tag,
    User,
    Wish,
    WorkProject,
)
from app.models.schema import SettingsIn

BACKUP_VERSION = "1.0"

EXPORT_TABLES = {
    "categories": Category,
    "tags": Tag,
    "records": Record,
    "record_tags": RecordTag,
    "photos": Photo,
    "works": WorkProject,
    "media": MediaCollection,
    "quotes": Quote,
    "wishes": Wish,
    "achievements": Achievement,
    "emotions": EmotionRecord,
    "record_links": RecordLink,
}

# 导入时禁止覆盖的字段（安全）
BANNED_FIELDS = {"password_hash", "session_id", "user_id"}


async def get_settings(db: AsyncSession, user_id: int) -> dict:
    row = (
        await db.execute(select(SettingsModel).where(SettingsModel.user_id == user_id))
    ).scalar_one_or_none()
    if row is None:
        row = SettingsModel(user_id=user_id)
        db.add(row)
        await db.commit()
        await db.refresh(row)
    user = await db.get(User, user_id)
    return {
        "theme": row.theme,
        "dark_mode": row.dark_mode,
        "font_size": row.font_size,
        "default_category_id": row.default_category_id,
        "default_visibility": row.default_visibility,
        "auto_media_record": bool(row.auto_media_record),
        "remind_enabled": bool(row.remind_enabled),
        "remind_days": row.remind_days,
        "nickname": user.nickname,
        "signature": user.signature,
        "last_backup_at": row.last_backup_at.strftime("%Y-%m-%d %H:%M:%S") if row.last_backup_at else None,
    }


async def mark_backup(db: AsyncSession, user_id: int) -> None:
    row = (
        await db.execute(select(SettingsModel).where(SettingsModel.user_id == user_id))
    ).scalar_one_or_none()
    if row is None:
        row = SettingsModel(user_id=user_id)
        db.add(row)
    row.last_backup_at = datetime.now()
    await db.commit()


async def update_settings(db: AsyncSession, user_id: int, payload: SettingsIn) -> dict:
    row = (
        await db.execute(select(SettingsModel).where(SettingsModel.user_id == user_id))
    ).scalar_one_or_none()
    if row is None:
        row = SettingsModel(user_id=user_id)
        db.add(row)
        await db.flush()
    user = await db.get(User, user_id)

    data = payload.model_dump(exclude_unset=True)
    if "nickname" in data:
        user.nickname = data.pop("nickname")
    if "signature" in data:
        user.signature = data.pop("signature")
    if "password" in data and data["password"]:
        user.password_hash = hash_password(data.pop("password"))
    else:
        data.pop("password", None)

    for field, value in data.items():
        if value is not None or field == "default_category_id":
            setattr(row, field, int(value) if isinstance(value, bool) else value)
    await db.commit()
    return await get_settings(db, user_id)


# ---------- 导出 ----------


def _row_to_dict(row, keep_id: bool = True) -> dict:
    result = {}
    for col in row.__table__.columns:
        if col.name in BANNED_FIELDS:
            continue
        value = getattr(row, col.name)
        if isinstance(value, datetime):
            value = value.strftime("%Y-%m-%d %H:%M:%S")
        result[col.name] = value
    return result


async def export_json(db: AsyncSession, user_id: int) -> dict:
    user = await db.get(User, user_id)
    data = {
        "version": BACKUP_VERSION,
        "exported_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user": {
            "username": user.username,
            "nickname": user.nickname,
            "signature": user.signature,
        },
    }
    for name, model in EXPORT_TABLES.items():
        stmt = select(model).where(model.user_id == user_id)
        rows = ((await db.execute(stmt)).scalars().all())
        data[name] = [_row_to_dict(r) for r in rows]
    return data


def _safe_filename(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]', "_", name)[:60].strip() or "untitled"


def _md_front_matter(meta: dict) -> str:
    lines = ["---"]
    for key, value in meta.items():
        if value in (None, "", []):
            continue
        if isinstance(value, list):
            lines.append(f"{key}: [{', '.join(str(v) for v in value)}]")
        else:
            lines.append(f"{key}: {value}")
    lines.append("---\n")
    return "\n".join(lines)


async def export_markdown_zip(db: AsyncSession, user_id: int) -> BytesIO:
    buf = BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # 记录
        records = (
            (
                await db.execute(
                    select(Record)
                    .where(Record.user_id == user_id, Record.is_deleted == 0)
                    .order_by(Record.created_at.asc())
                )
            )
            .scalars()
            .all()
        )
        cats = {
            c.id: c.name
            for c in ((await db.execute(select(Category).where(Category.user_id == user_id))).scalars().all())
        }
        tag_rows = (
            await db.execute(
                select(RecordTag.record_id, Tag.name)
                .join(Tag, Tag.id == RecordTag.tag_id)
                .where(RecordTag.user_id == user_id, Tag.is_deleted == 0)
            )
        ).all()
        tags_map: dict[int, list[str]] = {}
        for rid, name in tag_rows:
            tags_map.setdefault(rid, []).append(name)

        for r in records:
            date_dir = f"{r.created_at:%Y/%m}"
            meta = _md_front_matter(
                {
                    "title": r.title,
                    "date": r.created_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "category": cats.get(r.category_id, ""),
                    "tags": tags_map.get(r.id, []),
                    "mood": r.mood,
                    "location": r.location,
                }
            )
            body = f"# {r.title or '无题'}\n\n{r.content}\n"
            filename = f"records/{date_dir}/{r.created_at:%Y-%m-%d}-{_safe_filename(r.title or '无题')}.md"
            zf.writestr(filename, meta + body)

        # 作品
        works = (
            (
                await db.execute(
                    select(WorkProject).where(WorkProject.user_id == user_id, WorkProject.is_deleted == 0)
                )
            )
            .scalars()
            .all()
        )
        for w in works:
            meta = _md_front_matter(
                {
                    "name": w.name,
                    "tech_stack": w.tech_stack,
                    "status": w.status,
                    "preview_url": w.preview_url,
                    "repo_url": w.repo_url,
                }
            )
            zf.writestr(f"works/{_safe_filename(w.name)}.md", meta + (w.description or ""))

        # 收藏
        medias = (
            (
                await db.execute(
                    select(MediaCollection).where(
                        MediaCollection.user_id == user_id, MediaCollection.is_deleted == 0
                    )
                )
            )
            .scalars()
            .all()
        )
        type_names = {"movie": "电影", "drama": "剧集", "music": "音乐", "book": "书单"}
        for m in medias:
            meta = _md_front_matter(
                {"title": m.title, "creator": m.creator, "rating": m.rating, "finish_at": m.finish_at}
            )
            zf.writestr(
                f"media/{type_names.get(m.type, m.type)}-{_safe_filename(m.title)}.md",
                meta + (m.remark or ""),
            )

        # 原图（如果文件存在）
        photos = (
            (
                await db.execute(
                    select(Photo).where(Photo.user_id == user_id, Photo.is_deleted == 0)
                )
            )
            .scalars()
            .all()
        )
        base = Path(settings.storage_dir)
        for p in photos:
            full = base / p.original_path
            if full.is_file():
                zf.write(full, f"images/{p.original_path}")

    buf.seek(0)
    return buf


# ---------- 导入 ----------


def _parse_dt_value(value):
    if value in (None, ""):
        return None
    if isinstance(value, str):
        for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
            try:
                parsed = datetime.strptime(value, fmt)
                return parsed if fmt != "%Y-%m-%d" else parsed.date()
            except ValueError:
                continue
    return value


async def import_backup(db: AsyncSession, user_id: int, file: UploadFile, mode: str) -> dict:
    raw = await file.read()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise param_error("备份文件不是有效的 JSON")
    if str(data.get("version")) != BACKUP_VERSION:
        raise param_error(f"备份版本不兼容（期望 {BACKUP_VERSION}）")

    if mode == "overwrite":
        for model in EXPORT_TABLES.values():
            await db.execute(delete(model).where(model.user_id == user_id))

    imported: dict[str, int] = {}
    skipped = 0
    for name, model in EXPORT_TABLES.items():
        rows = data.get(name) or []
        if not isinstance(rows, list):
            continue
        count = 0
        for row_data in rows:
            if not isinstance(row_data, dict):
                continue
            clean = {k: v for k, v in row_data.items() if k not in BANNED_FIELDS}
            clean["user_id"] = user_id
            # 时间字段还原
            for col in model.__table__.columns:
                if col.name in clean and str(col.type).startswith(("DATETIME", "DATE")):
                    clean[col.name] = _parse_dt_value(clean[col.name])
            row_id = clean.get("id")
            if mode == "merge" and row_id is not None:
                exists = await db.get(model, row_id)
                if exists is not None:
                    skipped += 1
                    continue
            try:
                db.add(model(**clean))
                await db.flush()
                count += 1
            except Exception:
                skipped += 1
                await db.rollback()
                # 回滚后需要重新开始事务上下文
                raise param_error(f"导入 {name} 时出错，已中止")
        imported[name] = count

    await db.commit()
    return {"imported": imported, "skipped": skipped}
