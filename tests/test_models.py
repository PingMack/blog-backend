"""ORM 模型结构测试（检查表名、LONGTEXT、外键级联等关键设计）。"""

from __future__ import annotations

from sqlalchemy.dialects import mysql
from sqlalchemy.schema import CreateTable

import app.models  # noqa: F401
from app.database.base import Base
from app.models import BlogArticle, BlogArticleTag


def test_all_tables_registered():
    assert set(Base.metadata.tables) == {
        "blog_article",
        "blog_category",
        "blog_tag",
        "blog_article_tag",
    }


def test_article_content_is_longtext_on_mysql():
    ddl = str(CreateTable(BlogArticle.__table__).compile(dialect=mysql.dialect()))
    assert "LONGTEXT" in ddl
    assert "UNIQUE" in ddl  # slug 唯一


def test_article_tag_unique_and_cascade():
    table = BlogArticleTag.__table__
    ddl = str(CreateTable(table).compile(dialect=mysql.dialect()))

    # article_id + tag_id 组合唯一
    unique_constraints = [c for c in table.constraints if c.__class__.__name__ == "UniqueConstraint"]
    assert len(unique_constraints) == 1
    assert {col.name for col in unique_constraints[0].columns} == {"article_id", "tag_id"}

    # 删除文章/标签时关联记录级联删除
    assert "ON DELETE CASCADE" in ddl
