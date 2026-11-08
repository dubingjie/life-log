from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, Integer, SmallInteger, String, Text, func
from sqlalchemy.dialects.mysql import BIGINT as BigInteger
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class User(Base, TimestampMixin):
    __tablename__ = "user"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nickname: Mapped[str] = mapped_column(String(50), default="")
    signature: Mapped[str] = mapped_column(String(200), default="")
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class Session(Base):
    __tablename__ = "session"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(String(128), unique=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    expire_at: Mapped[datetime] = mapped_column(DateTime)
    user_agent: Mapped[str] = mapped_column(String(512), default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Category(Base, TimestampMixin):
    __tablename__ = "category"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    name: Mapped[str] = mapped_column(String(50))
    color: Mapped[str] = mapped_column(String(20), default="#a87c5c")
    sort: Mapped[int] = mapped_column(Integer, default=0)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class Tag(Base, TimestampMixin):
    __tablename__ = "tag"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    name: Mapped[str] = mapped_column(String(50))
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class Record(Base, TimestampMixin):
    __tablename__ = "record"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    category_id: Mapped[int | None] = mapped_column(BigInteger(unsigned=True), nullable=True, index=True)
    record_type: Mapped[int] = mapped_column(SmallInteger, default=0, index=True)
    title: Mapped[str] = mapped_column(String(200), default="")
    content: Mapped[str] = mapped_column(LONGTEXT)
    mood: Mapped[str] = mapped_column(String(30), default="")
    location: Mapped[str] = mapped_column(String(100), default="")
    is_pinned: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_draft: Mapped[int] = mapped_column(SmallInteger, default=0, index=True)
    visibility: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)


class RecordTag(Base):
    __tablename__ = "record_tag"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    record_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    tag_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Photo(Base, TimestampMixin):
    __tablename__ = "photo"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    record_id: Mapped[int | None] = mapped_column(BigInteger(unsigned=True), nullable=True, index=True)
    original_path: Mapped[str] = mapped_column(String(512))
    medium_path: Mapped[str] = mapped_column(String(512), default="")
    processed_path: Mapped[str] = mapped_column(String(512), default="")
    thumbnail_path: Mapped[str] = mapped_column(String(512), default="")
    file_name: Mapped[str] = mapped_column(String(255))
    file_size: Mapped[int] = mapped_column(BigInteger, default=0)
    mime_type: Mapped[str] = mapped_column(String(100))
    width: Mapped[int] = mapped_column(Integer, default=0)
    height: Mapped[int] = mapped_column(Integer, default=0)
    sort: Mapped[int] = mapped_column(Integer, default=0)
    is_cover: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), index=True)


class WorkProject(Base, TimestampMixin):
    __tablename__ = "work_project"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    name: Mapped[str] = mapped_column(String(200))
    intro: Mapped[str] = mapped_column(String(500), default="")
    description: Mapped[str | None] = mapped_column(LONGTEXT, nullable=True)
    tech_stack: Mapped[str] = mapped_column(String(300), default="")
    status: Mapped[int] = mapped_column(SmallInteger, default=0, index=True)
    preview_url: Mapped[str] = mapped_column(String(512), default="")
    repo_url: Mapped[str] = mapped_column(String(512), default="")
    cover_photo_id: Mapped[int | None] = mapped_column(BigInteger(unsigned=True), nullable=True)
    start_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    finish_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class MediaCollection(Base, TimestampMixin):
    __tablename__ = "media_collection"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    type: Mapped[str] = mapped_column(String(20), index=True)
    title: Mapped[str] = mapped_column(String(200))
    creator: Mapped[str] = mapped_column(String(100), default="")
    cover_path: Mapped[str] = mapped_column(String(512), default="")
    status: Mapped[int] = mapped_column(SmallInteger, default=0, index=True)
    rating: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    finish_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class Wish(Base, TimestampMixin):
    __tablename__ = "wish"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[int] = mapped_column(SmallInteger, default=0, index=True)
    progress: Mapped[int] = mapped_column(SmallInteger, default=0)
    shelve_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    expect_finish_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    finish_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class Achievement(Base, TimestampMixin):
    __tablename__ = "achievement"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    title: Mapped[str] = mapped_column(String(200))
    remark: Mapped[str | None] = mapped_column(Text, nullable=True)
    wish_id: Mapped[int | None] = mapped_column(BigInteger(unsigned=True), nullable=True)
    finish_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_pinned: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class EmotionRecord(Base, TimestampMixin):
    __tablename__ = "emotion_record"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    emotion: Mapped[str] = mapped_column(String(30))
    remark: Mapped[str] = mapped_column(String(200), default="")
    record_date: Mapped[date] = mapped_column(Date, index=True)
    record_id: Mapped[int | None] = mapped_column(BigInteger(unsigned=True), nullable=True)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class RecordLink(Base):
    __tablename__ = "record_link"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    record_id: Mapped[int] = mapped_column(BigInteger(unsigned=True))
    target_type: Mapped[str] = mapped_column(String(20))
    target_id: Mapped[int] = mapped_column(BigInteger(unsigned=True))
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Quote(Base, TimestampMixin):
    __tablename__ = "quote"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    media_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    content: Mapped[str] = mapped_column(Text)
    position: Mapped[str] = mapped_column(String(100), default="")
    sort: Mapped[int] = mapped_column(Integer, default=0)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class Template(Base, TimestampMixin):
    __tablename__ = "template"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), index=True)
    name: Mapped[str] = mapped_column(String(50))
    type: Mapped[str] = mapped_column(String(20))
    config: Mapped[dict] = mapped_column(JSON)
    preview_path: Mapped[str] = mapped_column(String(512), default="")
    is_builtin: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_deleted: Mapped[int] = mapped_column(SmallInteger, default=0)


class SettingsModel(Base):
    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(BigInteger(unsigned=True), primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger(unsigned=True), unique=True)
    theme: Mapped[str] = mapped_column(String(20), default="archive")
    dark_mode: Mapped[str] = mapped_column(String(10), default="auto")
    font_size: Mapped[str] = mapped_column(String(10), default="normal")
    default_category_id: Mapped[int | None] = mapped_column(BigInteger(unsigned=True), nullable=True)
    default_visibility: Mapped[int] = mapped_column(SmallInteger, default=0)
    auto_media_record: Mapped[int] = mapped_column(SmallInteger, default=1)
    remind_enabled: Mapped[int] = mapped_column(SmallInteger, default=0)
    remind_days: Mapped[int] = mapped_column(Integer, default=3)
    last_backup_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
