"""标签相关的请求和响应模型。"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.article import ArticleListItem
from app.schemas.common import ORMModel, Page, SLUG_PATTERN


class TagCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=30, description="标签名称")
    slug: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=SLUG_PATTERN,
        description="标签唯一标识",
    )


class TagUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=30)
    slug: str | None = Field(None, min_length=1, max_length=50, pattern=SLUG_PATTERN)


class TagOut(ORMModel):
    id: int
    name: str
    slug: str
    created_at: datetime


class TagDetailOut(TagOut):
    """标签详情 + 该标签下的文章列表。"""

    articles: Page[ArticleListItem]
