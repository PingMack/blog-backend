"""FastAPI 应用入口。

启动命令（在 backend/ 目录下）：

    uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

Swagger 文档：http://127.0.0.1:8000/docs
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.database.session import engine
from app.routers import archive, article, category, tag, upload
from app.schemas.common import ApiResponse
from app.utils.response import success
from app.utils.storage import ensure_upload_dirs

logging.basicConfig(
    level=logging.DEBUG if get_settings().debug else logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动/关闭时的钩子。

    注意：这里只创建图片目录，**不会**自动建表或修改数据库，
    建表必须显式执行 python scripts/init_db.py。
    """
    settings = get_settings()
    ensure_upload_dirs(settings.upload_path)
    logger.info("应用启动，图片目录：%s", settings.upload_path)
    yield
    await engine.dispose()
    logger.info("应用关闭，数据库连接已释放")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="个人技术博客后端 API。统一返回 {code, message, data}。",
        lifespan=lifespan,
    )

    register_exception_handlers(app)

    if settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # ---------- API 路由 ----------
    api_router = APIRouter(prefix=settings.api_v1_prefix)

    # 前台公开接口
    api_router.include_router(article.router)
    api_router.include_router(category.router)
    api_router.include_router(tag.router)
    api_router.include_router(archive.router)

    # 后台管理接口（受 require_admin_access 依赖保护）
    api_router.include_router(article.admin_router)
    api_router.include_router(category.admin_router)
    api_router.include_router(tag.admin_router)
    api_router.include_router(upload.admin_router)

    @api_router.get("/health", response_model=ApiResponse[dict], tags=["系统"], summary="健康检查")
    async def health():
        return success({"status": "ok", "version": settings.app_version})

    app.include_router(api_router)

    @app.get("/", include_in_schema=False)
    async def root():
        return success(
            {
                "name": settings.app_name,
                "version": settings.app_version,
                "docs": "/docs",
                "api": settings.api_v1_prefix,
            }
        )

    # ---------- 本地开发时的图片静态访问 ----------
    # 生产环境由 Nginx 直接提供 /uploads，可将 SERVE_UPLOADS 设为 false
    if settings.serve_uploads:
        settings.upload_path.mkdir(parents=True, exist_ok=True)
        app.mount(
            settings.upload_mount_path,
            StaticFiles(directory=str(settings.upload_path)),
            name="uploads",
        )

    return app


app = create_app()
