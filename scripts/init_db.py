"""初始化数据库表（幂等，不会删除或覆盖已有数据）。

使用方法（在 backend/ 目录下执行）：

    python scripts/init_db.py

前置条件：MySQL 中已经创建好数据库（见 scripts/create_database.sql）。
本脚本只创建四张博客数据表，不会创建数据库本身。
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# 保证从任意工作目录执行时都能导入 app 包（也保证能导入同目录的 _common）
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _common import configure_console_encoding, mask_database_url  # noqa: E402
from sqlalchemy import inspect, text  # noqa: E402

import app.models  # noqa: E402,F401  导入模型以注册到 Base.metadata
from app.core.config import get_settings  # noqa: E402
from app.database.base import Base  # noqa: E402
from app.database.session import engine  # noqa: E402
from app.utils.storage import ensure_upload_dirs  # noqa: E402


async def _list_tables(conn) -> set[str]:
    """读取当前数据库中已存在的表名。"""
    return set(
        await conn.run_sync(lambda sync_conn: inspect(sync_conn).get_table_names())
    )


async def init_db() -> None:
    settings = get_settings()
    expected_tables = [table.name for table in Base.metadata.sorted_tables]

    print("=" * 68)
    print("个人技术博客 - 数据库表初始化")
    print(f"连接串：{mask_database_url(settings.sqlalchemy_database_url)}")
    print("=" * 68)

    async with engine.begin() as conn:
        # 1. 测试数据库连接
        await conn.execute(text("SELECT 1"))
        print("数据库连接：成功")

        # 2. 记录建表前的表，用于输出本次实际新建了哪些表
        tables_before = await _list_tables(conn)

        # 3. create_all 只创建不存在的表；已存在的表和数据不会被修改
        await conn.run_sync(Base.metadata.create_all)

        tables_after = await _list_tables(conn)

    created_tables = sorted(tables_after - tables_before)

    print("\n数据表状态：")
    for name in expected_tables:
        if name in created_tables:
            state = "本次新建"
        elif name in tables_after:
            state = "已存在"
        else:
            state = "未创建（请检查权限）"
        print(f"  - {name}: {state}")

    if created_tables:
        print(f"\n本次新建 {len(created_tables)} 张表：{', '.join(created_tables)}")
    else:
        print("\n本次没有新建表（四张表均已存在），已有数据保持不变。")

    # 确保图片目录存在（不会删除已有图片）
    ensure_upload_dirs(settings.upload_path)
    print(f"\n图片目录：{settings.upload_path}")
    print("初始化完成：未删除、未清空任何已有数据。")

    await engine.dispose()


if __name__ == "__main__":
    configure_console_encoding()
    try:
        asyncio.run(init_db())
    except Exception as exc:  # noqa: BLE001
        print("\n初始化失败：", exc)
        print("请检查：")
        print("  1. .env 中的 MYSQL_HOST / MYSQL_PORT / MYSQL_USER / MYSQL_PASSWORD 是否正确")
        print("  2. MySQL 中是否已经创建数据库（见 scripts/create_database.sql）")
        print("  3. MySQL 用户是否有 CREATE / ALTER / INDEX / REFERENCES 权限")
        sys.exit(1)
