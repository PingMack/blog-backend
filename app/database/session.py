"""异步数据库引擎和 Session 管理。"""

from __future__ import annotations

import logging
from collections.abc import AsyncGenerator

from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

logger = logging.getLogger(__name__)

settings = get_settings()

engine_kwargs: dict = {
    "echo": settings.db_echo,
    "pool_pre_ping": True,
}

# SQLite（仅测试使用）不支持这些连接池参数
if not settings.sqlalchemy_database_url.startswith("sqlite"):
    engine_kwargs.update(
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,  # MySQL 默认 8 小时断连，提前回收连接
    )

engine = create_async_engine(settings.sqlalchemy_database_url, **engine_kwargs)

# expire_on_commit=False：commit 后仍可读取 ORM 对象属性，方便直接序列化返回
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


if settings.sqlalchemy_database_url.startswith("sqlite"):
    # SQLite 默认不启用外键约束，测试时显式打开
    @event.listens_for(engine.sync_engine, "connect")
    def _enable_sqlite_foreign_keys(dbapi_connection, connection_record):  # noqa: ANN001
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖：为每个请求提供一个 AsyncSession。

    正常流程由 service 层显式 commit；出现异常时统一回滚。
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
