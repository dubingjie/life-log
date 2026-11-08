from pydantic import BaseModel, Field


class PageQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=20, ge=1, le=100)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    password: str = Field(min_length=1, max_length=128)


MOODS = ("很好", "愉快", "平静", "疲惫", "低落", "复杂")


class RecordLinkIn(BaseModel):
    target_type: str = Field(pattern="^(wish|work)$")
    target_id: int = Field(gt=0)


class RecordIn(BaseModel):
    record_type: int = Field(default=0, ge=0, le=3)
    title: str = Field(default="", max_length=200)
    content: str = ""
    category_id: int | None = None
    tag_ids: list[int] = []
    new_tags: list[str] = []
    mood: str = ""
    location: str = Field(default="", max_length=100)
    photo_ids: list[int] = []
    links: list[RecordLinkIn] = []
    is_pinned: bool = False
    is_draft: bool = False
    created_at: str | None = None  # YYYY-MM-DD HH:mm:ss


class RecordUpdate(BaseModel):
    record_type: int | None = Field(default=None, ge=0, le=3)
    title: str | None = Field(default=None, max_length=200)
    content: str | None = None
    category_id: int | None = None
    tag_ids: list[int] | None = None
    new_tags: list[str] | None = None
    mood: str | None = None
    location: str | None = Field(default=None, max_length=100)
    photo_ids: list[int] | None = None
    links: list[RecordLinkIn] | None = None
    is_pinned: bool | None = None
    is_draft: bool | None = None
    created_at: str | None = None


class AutosaveIn(BaseModel):
    id: int | None = None
    title: str = Field(default="", max_length=200)
    content: str = ""


class PhotoPatch(BaseModel):
    record_id: int | None = None
    sort: int | None = None
    is_cover: bool | None = None


class CategoryIn(BaseModel):
    name: str = Field(min_length=1, max_length=50)
    color: str = Field(default="#a87c5c", max_length=20)
    sort: int = 0


class WorkIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    intro: str = Field(default="", max_length=500)
    description: str | None = None
    tech_stack: list[str] = []
    status: int = Field(default=0, ge=0, le=2)
    preview_url: str = Field(default="", max_length=512)
    repo_url: str = Field(default="", max_length=512)
    cover_photo_id: int | None = None
    start_at: str | None = None
    finish_at: str | None = None


class WorkUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    intro: str | None = Field(default=None, max_length=500)
    description: str | None = None
    tech_stack: list[str] | None = None
    status: int | None = Field(default=None, ge=0, le=2)
    preview_url: str | None = Field(default=None, max_length=512)
    repo_url: str | None = Field(default=None, max_length=512)
    cover_photo_id: int | None = None
    start_at: str | None = None
    finish_at: str | None = None


class SortItem(BaseModel):
    id: int
    sort: int


class SortIn(BaseModel):
    items: list[SortItem]


class MediaIn(BaseModel):
    type: str = Field(pattern="^(movie|drama|music|book)$")
    title: str = Field(min_length=1, max_length=200)
    creator: str = Field(default="", max_length=100)
    cover_path: str = Field(default="", max_length=512)
    status: int = Field(default=0, ge=0, le=3)
    rating: int | None = Field(default=None, ge=1, le=5)
    remark: str | None = None
    finish_at: str | None = None


class MediaUpdate(BaseModel):
    type: str | None = Field(default=None, pattern="^(movie|drama|music|book)$")
    title: str | None = Field(default=None, min_length=1, max_length=200)
    creator: str | None = Field(default=None, max_length=100)
    cover_path: str | None = Field(default=None, max_length=512)
    status: int | None = Field(default=None, ge=0, le=3)
    rating: int | None = Field(default=None, ge=1, le=5)
    remark: str | None = None
    finish_at: str | None = None


class QuoteIn(BaseModel):
    media_id: int
    content: str = Field(min_length=1)
    position: str = Field(default="", max_length=100)


class WishIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str | None = None
    status: int = Field(default=0, ge=0, le=3)
    progress: int = Field(default=0, ge=0, le=100)
    shelve_reason: str | None = None
    expect_finish_at: str | None = None


class WishUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None
    status: int | None = Field(default=None, ge=0, le=3)
    progress: int | None = Field(default=None, ge=0, le=100)
    shelve_reason: str | None = None
    expect_finish_at: str | None = None
    finish_at: str | None = None


class AchievementIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    remark: str | None = None
    wish_id: int | None = None
    finish_at: str | None = None
    is_pinned: bool = False


class EmotionIn(BaseModel):
    emotion: str = Field(min_length=1, max_length=30)
    remark: str = Field(default="", max_length=200)
    record_date: str
    record_id: int | None = None


class SettingsIn(BaseModel):
    theme: str | None = None
    dark_mode: str | None = None
    font_size: str | None = None
    default_category_id: int | None = None
    default_visibility: int | None = None
    auto_media_record: bool | None = None
    remind_enabled: bool | None = None
    remind_days: int | None = None
    nickname: str | None = Field(default=None, max_length=50)
    signature: str | None = Field(default=None, max_length=200)
    password: str | None = Field(default=None, min_length=6, max_length=128)
