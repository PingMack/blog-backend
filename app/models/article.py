"""文章模型。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, SmallInteger, String, Text
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin
from app.models.category import BlogCategory
from app.models.tag import BlogTag


class BlogArticle(TimestampMixin, Base):
    __tablename__ = "blog_article"
    __table_args__ = (
        Index("ix_blog_article_status_published_at", "status", "published_at"),
        Index("ix_blog_article_category_id", "category_id"),
        {
            "comment": "文章表",
            "mysql_charset": "utf8mb4",
            "mysql_collate": "utf8mb4_unicode_ci",
        },
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    category_id: Mapped[int | None] = mapped_column(
        ForeignKey("blog_category.id", ondelete="SET NULL"),
        nullable=True,
        comment="分类 ID，可以为空",
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False, comment="文章标题")
    slug: Mapped[str] = mapped_column(
        String(200), nullable=False, unique=True, comment="文章唯一标识"
    )
    summary: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="文章摘要"
    )
    # MySQL 使用 LONGTEXT；其他数据库（测试用 SQLite）退化为 Text
    content: Mapped[str] = mapped_column(
        Text().with_variant(LONGTEXT(), "mysql"),
        nullable=False,
        comment="Markdown 正文",
    )
    cover: Mapped[str | None] = mapped_column(
        String(500), nullable=True, comment="封面图片路径/URL"
    )
    status: Mapped[int] = mapped_column(
        SmallInteger,
        nullable=False,
        default=0,
        server_default="0",
        comment="状态：0 草稿，1 已发布",
    )
    view_count: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0, server_default="0", comment="阅读次数"
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime, nullable=True, comment="发布时间"
    )

    category: Mapped[BlogCategory | None] = relationship(
        back_populates="articles", lazy="selectin"
    )
    tags: Mapped[list[BlogTag]] = relationship(
        secondary="blog_article_tag",
        lazy="selectin",
        order_by="BlogTag.id",
        # 删除文章时不依赖 ORM 逐条删除关联表记录：
        # service 层会显式清理，数据库外键也配置了 ON DELETE CASCADE。
        passive_deletes=True,
    )
