import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

logger = logging.getLogger("app")

# 业务错误码（与《API 接口设计文档》1.4 一致）
PARAM_ERROR = (40001, 400)
AUTH_ERROR = (40101, 401)
FORBIDDEN = (40301, 403)
NOT_FOUND = (40401, 404)
CONFLICT = (40901, 409)
FILE_TOO_LARGE = (41301, 413)
FILE_TYPE_UNSUPPORTED = (41501, 415)
RATE_LIMITED = (42901, 429)
SERVER_ERROR = (50001, 500)


class BizException(Exception):
    def __init__(self, code: int, message: str, http_status: int = 400):
        self.code = code
        self.message = message
        self.http_status = http_status
        super().__init__(message)


def auth_error(message: str = "请先登录") -> BizException:
    code, http = AUTH_ERROR
    return BizException(code, message, http)


def not_found(message: str = "资源不存在") -> BizException:
    code, http = NOT_FOUND
    return BizException(code, message, http)


def param_error(message: str = "参数校验失败") -> BizException:
    code, http = PARAM_ERROR
    return BizException(code, message, http)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(BizException)
    async def biz_handler(_: Request, exc: BizException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.http_status,
            content={"code": exc.code, "message": exc.message, "data": None},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
        code, http = PARAM_ERROR
        first = exc.errors()[0] if exc.errors() else {}
        loc = ".".join(str(x) for x in first.get("loc", []) if x not in ("body", "query", "path"))
        msg = f"{loc}: {first.get('msg', '参数错误')}" if loc else "参数校验失败"
        return JSONResponse(status_code=http, content={"code": code, "message": msg, "data": None})

    @app.exception_handler(Exception)
    async def unknown_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("unhandled error: %s", exc)
        code, http = SERVER_ERROR
        return JSONResponse(
            status_code=http,
            content={"code": code, "message": "服务器内部错误", "data": None},
        )
