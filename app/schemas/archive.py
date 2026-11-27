"""归档相关响应模型。"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.article import ArticleListItem


class ArchiveMonth(BaseModel):
    """某年某月的归档。"""

    year: int
    month: int
    count: int
    articles: list[ArticleListItem] = Field(default_factory=list)
