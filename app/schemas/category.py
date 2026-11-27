"""分类相关的请求和响应模型。"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.article import ArticleListItem
from app.schemas.common import ORMModel, Page, SLUG_PATTERN


class CategoryCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="分类名称")
    slug: str = Field(
        ...,
        min_length=1,
        max_length=50,
        pattern=SLUG_PATTERN,
        description="分类唯一标识",
    )
    description: str | None = Field(None, max_length=255, description="分类描述")
    sort: int = Field(0, description="排序值，越小越靠前")


class CategoryUpdate(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=50)
    slug: str | None = Field(None, min_length=1, max_length=50, pattern=SLUG_PATTERN)
    description: str | None = Field(None, max_length=255)
    sort: int | None = None


class CategoryOut(ORMModel):
    id: int
    name: str
    slug: str
    description: str | None = None
    sort: int
    created_at: datetime
    updated_at: datetime


class CategoryDetailOut(CategoryOut):
    """分类详情 + 该分类下的文章列表。"""

    articles: Page[ArticleListItem]
