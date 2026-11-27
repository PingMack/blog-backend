"""SQLAlchemy 声明式基类、时间戳 Mixin 和约束命名规范。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from app.utils.time import utcnow

# 统一的约束命名规范，便于后续使用 Alembic 做迁移
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """所有 ORM 模型的基类。"""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class TimestampMixin:
    """创建时间和更新时间。

    同时设置 Python 端默认值和数据库端默认值：
    - Python 端保证 flush 后对象上能直接读到值（expire_on_commit=False 时很实用）
    - 数据库端保证直接用 SQL 插入时也有默认值
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=utcnow,
        # CURRENT_TIMESTAMP 在 MySQL / SQLite 上都是合法的默认值
        server_default=func.current_timestamp(),
        comment="创建时间",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=utcnow,
        onupdate=utcnow,
        server_default=func.current_timestamp(),
        comment="更新时间",
    )
