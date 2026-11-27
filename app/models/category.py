"""文章分类模型。"""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin

if TYPE_CHECKING:  # 仅用于类型检查，避免循环导入
    from app.models.article import BlogArticle


class BlogCategory(TimestampMixin, Base):
    __tablename__ = "blog_category"
    __table_args__ = {
        "comment": "文章分类表",
        "mysql_charset": "utf8mb4",
        "mysql_collate": "utf8mb4_unicode_ci",
    }

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="分类名称"
    )
    slug: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="分类唯一标识"
    )
    description: Mapped[str | None] = mapped_column(
        String(255), nullable=True, comment="分类描述"
    )
    sort: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="排序值，越小越靠前"
    )

    articles: Mapped[list[BlogArticle]] = relationship(back_populates="category")
