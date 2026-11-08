import uuid
from datetime import datetime
from pathlib import Path
from typing import Protocol

from app.config import settings


class Storage(Protocol):
    """存储抽象：业务代码只依赖这个接口，将来换对象存储只改实现。"""

    async def save(self, data: bytes, subdir: str, ext: str) -> str:
        """保存文件，返回相对路径（如 original/2026/03/xxxx.jpg）。"""
        ...

    def url(self, path: str) -> str:
        """把相对路径转成可访问的 URL。"""
        ...

    async def delete(self, path: str) -> None: ...


class LocalStorage:
    def __init__(self, base_dir: str | None = None, url_prefix: str | None = None):
        self.base = Path(base_dir or settings.storage_dir)
        self.url_prefix = url_prefix or settings.upload_url_prefix

    def _new_rel_path(self, subdir: str, ext: str) -> str:
        now = datetime.now()
        name = f"{uuid.uuid4().hex}{ext}"
        return f"{subdir}/{now:%Y}/{now:%m}/{name}"

    async def save(self, data: bytes, subdir: str, ext: str) -> str:
        rel = self._new_rel_path(subdir, ext)
        full = self.base / rel
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(data)
        return rel

    async def save_named(self, data: bytes, subdir: str, name: str) -> str:
        """与 save 同款，但文件名由调用方给定（用于原图/中图/缩略图同名三档）。"""
        now = datetime.now()
        rel = f"{subdir}/{now:%Y}/{now:%m}/{name}"
        full = self.base / rel
        full.parent.mkdir(parents=True, exist_ok=True)
        full.write_bytes(data)
        return rel

    def url(self, path: str) -> str:
        if not path:
            return ""
        return f"{self.url_prefix}/{path}"

    async def delete(self, path: str) -> None:
        full = (self.base / path).resolve()
        # 防路径穿越：只允许删除存储目录内的文件
        if self.base.resolve() in full.parents and full.is_file():
            full.unlink()


storage: Storage = LocalStorage()
