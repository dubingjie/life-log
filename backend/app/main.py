import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import (
    auth,
    category,
    dashboard,
    goal,
    health,
    media,
    photo,
    record,
    recycle,
    search,
    tag,
    template,
    work,
)
from app.api import settings as settings_api
from app.common.exception import register_exception_handlers
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    from app.service import janitor_service

    Path(settings.storage_dir).mkdir(parents=True, exist_ok=True)
    janitor = janitor_service.start()
    yield
    janitor.cancel()


app = FastAPI(title="廿一札记 API", version="1.0.0", lifespan=lifespan)

register_exception_handlers(app)


@app.middleware("http")
async def csrf_guard(request: Request, call_next):
    # 写操作要求自定义头，配合 SameSite=Lax 防 CSRF
    if request.method in ("POST", "PUT", "PATCH", "DELETE") and request.url.path.startswith("/api"):
        if request.headers.get("x-requested-with") != "XMLHttpRequest":
            return JSONResponse(
                status_code=403,
                content={"code": 40301, "message": "请求被拒绝", "data": None},
            )
    return await call_next(request)


app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(record.router, prefix="/api")
app.include_router(photo.router, prefix="/api")
app.include_router(category.router, prefix="/api")
app.include_router(tag.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")
app.include_router(template.router, prefix="/api")
app.include_router(work.router, prefix="/api")
app.include_router(media.router, prefix="/api")
app.include_router(goal.router, prefix="/api")
app.include_router(search.router, prefix="/api")
app.include_router(recycle.router, prefix="/api")
app.include_router(settings_api.router, prefix="/api")

# 开发环境直接托管图片目录；生产由 Nginx 直出 /uploads
app.mount(
    settings.upload_url_prefix,
    StaticFiles(directory=settings.storage_dir, check_dir=False),
    name="uploads",
)
