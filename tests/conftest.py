"""pytest 公共配置。

测试使用 SQLite（aiosqlite）而不是 MySQL，避免本地运行测试时依赖数据库服务。
生产环境仍然使用 MySQL + asyncmy。
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

# 必须在导入 app 之前设置环境变量
TEST_ROOT = Path(tempfile.mkdtemp(prefix="personal-blog-tests-"))
TEST_DB_PATH = TEST_ROOT / "test.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB_PATH.as_posix()}"
os.environ["UPLOAD_DIR"] = str(TEST_ROOT / "uploads")
os.environ["IMAGE_BASE_URL"] = "/uploads"
os.environ["ADMIN_ALLOWED_NETWORKS"] = ""
os.environ["TRUST_PROXY_HEADERS"] = "false"
os.environ["SERVE_UPLOADS"] = "true"
os.environ["DB_ECHO"] = "false"

import pytest_asyncio  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

import app.models  # noqa: E402,F401  注册所有模型
from app.database.base import Base  # noqa: E402
from app.database.session import get_db  # noqa: E402
from app.main import app  # noqa: E402


@pytest_asyncio.fixture
async def engine():
    test_engine = create_async_engine(os.environ["DATABASE_URL"])
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield test_engine
    await test_engine.dispose()


@pytest_asyncio.fixture
async def session(engine):
    """直接访问数据库的 Session，用于构造特殊测试数据。"""
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db_session:
        yield db_session


@pytest_asyncio.fixture
async def client(engine):
    """覆盖 get_db 依赖，让接口使用测试数据库。"""
    factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_get_db():
        async with factory() as db_session:
            try:
                yield db_session
            except Exception:
                await db_session.rollback()
                raise

    app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
    app.dependency_overrides.clear()
