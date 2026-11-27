"""通用响应模型和小型共享模型。"""

from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

T = TypeVar("T")

# slug 统一规则：小写字母/数字，单词之间用连字符
SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class ORMModel(BaseModel):
    """允许从 SQLAlchemy 对象属性构造响应模型。"""

    model_config = ConfigDict(from_attributes=True)


class ApiResponse(BaseModel, Generic[T]):
    """统一响应格式。"""

    code: int = 0
    message: str = "success"
    data: T | None = None


class Page(BaseModel, Generic[T]):
    items: list[T] = Field(default_factory=list)
    total: int = 0
    page: int = 1
    page_size: int = 10
    pages: int = 0


class IdResult(BaseModel):
    id: int


class CategoryBrief(ORMModel):
    id: int
    name: str
    slug: str


class TagBrief(ORMModel):
    id: int
    name: str
    slug: str
