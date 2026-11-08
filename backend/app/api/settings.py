import json
from datetime import datetime

from fastapi import APIRouter, Depends, Form, UploadFile
from fastapi.responses import Response, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.common.auth import get_current_user
from app.common.response import ok
from app.database import get_db
from app.models.schema import SettingsIn
from app.service import settings_service

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(get_current_user)])


@router.get("")
async def get_settings(
    user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    return ok(await settings_service.get_settings(db, user_id))


@router.put("")
async def update_settings(
    payload: SettingsIn,
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return ok(await settings_service.update_settings(db, user_id, payload))


@router.get("/export")
async def export_json(
    user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    data = await settings_service.export_json(db, user_id)
    await settings_service.mark_backup(db, user_id)
    filename = f"memory-backup-{datetime.now():%Y%m%d}.json"
    return Response(
        content=json.dumps(data, ensure_ascii=False, indent=2, default=str),
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/export/markdown")
async def export_markdown(
    user_id: int = Depends(get_current_user), db: AsyncSession = Depends(get_db)
):
    buf = await settings_service.export_markdown_zip(db, user_id)
    await settings_service.mark_backup(db, user_id)
    filename = f"memory-markdown-{datetime.now():%Y%m%d}.zip"
    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/import")
async def import_backup(
    file: UploadFile,
    mode: str = Form("merge"),
    user_id: int = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if mode not in ("merge", "overwrite"):
        from app.common.exception import param_error

        raise param_error("mode 只能是 merge 或 overwrite")
    return ok(await settings_service.import_backup(db, user_id, file, mode))
