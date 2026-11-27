"""统一异常定义和全局异常处理器。

所有错误响应格式保持一致：

    {"code": 40001, "message": "参数错误", "data": null}

code 为业务错误码，HTTP 状态码保持语义正确（404、409 等）。
"""

from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class AppException(Exception):
    """业务异常基类。"""

    status_code: int = 400
    code: int = 40001
    default_message: str = "请求处理失败"

    def __init__(self, message: str | None = None):
        self.message = message or self.default_message
        super().__init__(self.message)


class BadRequestError(AppException):
    """参数/业务校验失败。"""

    status_code = 400
    code = 40001
    default_message = "参数错误"


class NotFoundError(AppException):
    """资源不存在。"""

    status_code = 404
    code = 40401
    default_message = "资源不存在"


class ConflictError(AppException):
    """唯一约束冲突，例如 slug 重复。"""

    status_code = 409
    code = 40901
    default_message = "资源冲突"


class ForbiddenError(AppException):
    """无访问权限。"""

    status_code = 403
    code = 40301
    default_message = "禁止访问"


class UploadError(AppException):
    """文件上传失败（格式、内容等）。"""

    status_code = 400
    code = 40002
    default_message = "文件上传失败"


class FileTooLargeError(AppException):
    """上传文件超过大小限制。"""

    status_code = 413
    code = 41301
    default_message = "文件过大"


def _error_body(code: int, message: str) -> dict:
    return {"code": code, "message": message, "data": None}


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=_error_body(exc.code, exc.message))


async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """把 Pydantic 校验错误转换成可读的中文提示。"""
    parts: list[str] = []
    for error in exc.errors():
        location = [str(item) for item in error.get("loc", ()) if item not in ("body", "query", "path", "header")]
        field = ".".join(location) or "请求参数"
        parts.append(f"{field}: {error.get('msg', '参数不合法')}")
    message = "参数校验失败：" + "；".join(parts)
    return JSONResponse(status_code=422, content=_error_body(40001, message))


async def http_exception_handler(
    request: Request, exc: StarletteHTTPException
) -> JSONResponse:
    """处理 FastAPI/Starlette 自带的 HTTPException（如 404 路由不存在）。"""
    message = exc.detail if isinstance(exc.detail, str) else "请求失败"
    if exc.status_code == 404 and message == "Not Found":
        message = "接口不存在"
    code = exc.status_code * 100 + 1
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(code, message),
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """兜底异常处理：返回 500，避免把堆栈信息暴露给客户端。"""
    logger.exception("未处理的异常: %s %s", request.method, request.url.path)
    message = "服务器内部错误"
    if get_settings().debug:
        message = f"服务器内部错误: {exc}"
    return JSONResponse(status_code=500, content=_error_body(50001, message))


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
