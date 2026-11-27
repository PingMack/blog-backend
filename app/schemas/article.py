"""文章相关的请求和响应模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import CategoryBrief, ORMModel, SLUG_PATTERN, TagBrief


class ArticleCreate(BaseModel):
    """新增文章请求体。"""

    title: str = Field(..., min_length=1, max_length=200, description="文章标题")
    slug: str = Field(
        ...,
        min_length=1,
        max_length=200,
        pattern=SLUG_PATTERN,
        description="文章唯一标识，只能包含小写字母、数字和连字符",
    )
    summary: str | None = Field(None, max_length=500, description="文章摘要")
    content: str = Field(..., min_length=1, description="Markdown 正文")
    cover: str | None = Field(None, max_length=500, description="封面图片 URL")
    category_id: int | None = Field(None, description="分类 ID")
    tag_ids: list[int] = Field(default_factory=list, description="标签 ID 列表")
    status: Literal[0, 1] = Field(0, description="0 草稿，1 已发布")


class ArticleUpdate(BaseModel):
    """修改文章请求体，未传的字段保持原值。"""

    title: str | None = Field(None, min_length=1, max_length=200)
    slug: str | None = Field(None, min_length=1, max_length=200, pattern=SLUG_PATTERN)
    summary: str | None = Field(None, max_length=500)
    content: str | None = Field(None, min_length=1)
    cover: str | None = Field(None, max_length=500)
    category_id: int | None = None
    tag_ids: list[int] | None = Field(None, description="传入空列表表示清空标签")
    status: Literal[0, 1] | None = None


class ArticleStatusUpdate(BaseModel):
    """修改文章发布状态。"""

    status: Literal[0, 1] = Field(..., description="0 草稿，1 已发布")


class ArticleListItem(ORMModel):
    """文章列表项（不含正文）。"""

    id: int
    title: str
    slug: str
    summary: str | None = None
    cover: str | None = None
    status: int
    view_count: int
    published_at: datetime | None = None
    created_at: datetime
    updated_at: datetime
    category: CategoryBrief | None = None
    tags: list[TagBrief] = Field(default_factory=list)


class ArticleDetail(ArticleListItem):
    """文章详情（含 Markdown 正文）。"""

    content: str
