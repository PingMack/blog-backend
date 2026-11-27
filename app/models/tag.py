"""标签模型和文章-标签关联模型。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base
from app.utils.time import utcnow


class BlogTag(Base):
    __tablename__ = "blog_tag"
    __table_args__ = {
        "comment": "标签表",
        "mysql_charset": "utf8mb4",
        "mysql_collate": "utf8mb4_unicode_ci",
    }

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    name: Mapped[str] = mapped_column(
        String(30), nullable=False, unique=True, comment="标签名称"
    )
    slug: Mapped[str] = mapped_column(
        String(50), nullable=False, unique=True, comment="标签唯一标识"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=utcnow,
        server_default=func.current_timestamp(),
        comment="创建时间",
    )


class BlogArticleTag(Base):
    """文章与标签的多对多关联表。

    删除文章或标签时数据库外键会级联删除关联记录；
    service 层也会显式清理，保证在未启用外键级联的环境下行为一致。
    """

    __tablename__ = "blog_article_tag"
    __table_args__ = (
        UniqueConstraint("article_id", "tag_id", name="uq_blog_article_tag_article_id_tag_id"),
        Index("ix_blog_article_tag_tag_id", "tag_id"),
        {
            "comment": "文章标签关联表",
            "mysql_charset": "utf8mb4",
            "mysql_collate": "utf8mb4_unicode_ci",
        },
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="主键")
    article_id: Mapped[int] = mapped_column(
        ForeignKey("blog_article.id", ondelete="CASCADE"),
        nullable=False,
        comment="文章 ID",
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey("blog_tag.id", ondelete="CASCADE"),
        nullable=False,
        comment="标签 ID",
    )
