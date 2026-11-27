"""文章接口：前台公开接口 + 后台管理接口。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_admin_access
from app.database.session import get_db
from app.schemas.article import (
    ArticleCreate,
    ArticleDetail,
    ArticleListItem,
    ArticleStatusUpdate,
    ArticleUpdate,
)
from app.schemas.common import ApiResponse, IdResult, Page
from app.services import article_service
from app.utils.response import page_data, success

router = APIRouter(prefix="/articles", tags=["前台-文章"])
admin_router = APIRouter(
    prefix="/admin/articles",
    tags=["后台-文章"],
    dependencies=[Depends(require_admin_access)],
)


# ==================== 前台接口 ====================


@router.get("", response_model=ApiResponse[Page[ArticleListItem]], summary="文章列表")
async def list_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="页码，从 1 开始")] = 1,
    page_size: Annotated[int, Query(ge=1, le=50, description="每页数量")] = 10,
    category: Annotated[str | None, Query(description="按分类 slug 筛选")] = None,
    tag: Annotated[str | None, Query(description="按标签 slug 筛选")] = None,
    keyword: Annotated[str | None, Query(max_length=100, description="标题关键词")] = None,
):
    items, total = await article_service.list_public_articles(
        db,
        page=page,
        page_size=page_size,
        category_slug=category,
        tag_slug=tag,
        keyword=keyword,
    )
    return success(page_data(items, total, page, page_size))


@router.get(
    "/{slug}",
    response_model=ApiResponse[ArticleDetail],
    summary="文章详情（会累计阅读次数）",
)
async def get_article(
    slug: Annotated[str, Path(min_length=1, max_length=200)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    article = await article_service.get_public_article(db, slug)
    return success(article)


# ==================== 后台管理接口 ====================


@admin_router.get(
    "",
    response_model=ApiResponse[Page[ArticleListItem]],
    summary="后台文章列表（含草稿）",
)
async def admin_list_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="页码，从 1 开始")] = 1,
    page_size: Annotated[int, Query(ge=1, le=100, description="每页数量")] = 10,
    status: Annotated[int | None, Query(ge=0, le=1, description="0 草稿，1 已发布")] = None,
    category_id: Annotated[int | None, Query(ge=1, description="分类 ID")] = None,
    tag_id: Annotated[int | None, Query(ge=1, description="标签 ID")] = None,
    keyword: Annotated[str | None, Query(max_length=100, description="标题关键词")] = None,
):
    items, total = await article_service.list_admin_articles(
        db,
        page=page,
        page_size=page_size,
        status=status,
        category_id=category_id,
        tag_id=tag_id,
        keyword=keyword,
    )
    return success(page_data(items, total, page, page_size))


@admin_router.get(
    "/{article_id}",
    response_model=ApiResponse[ArticleDetail],
    summary="后台文章详情（含 Markdown 正文）",
)
async def admin_get_article(
    article_id: Annotated[int, Path(ge=1)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    article = await article_service.get_admin_article(db, article_id)
    return success(article)


@admin_router.post(
    "",
    response_model=ApiResponse[ArticleDetail],
    status_code=201,
    summary="新增文章",
)
async def create_article(
    payload: ArticleCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    article = await article_service.create_article(db, payload)
    return success(article)


@admin_router.put(
    "/{article_id}",
    response_model=ApiResponse[ArticleDetail],
    summary="修改文章",
)
async def update_article(
    article_id: Annotated[int, Path(ge=1)],
    payload: ArticleUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    article = await article_service.update_article(db, article_id, payload)
    return success(article)


@admin_router.delete(
    "/{article_id}",
    response_model=ApiResponse[IdResult],
    summary="删除文章",
)
async def delete_article(
    article_id: Annotated[int, Path(ge=1)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await article_service.delete_article(db, article_id)
    return success(IdResult(id=article_id), "删除成功")


@admin_router.patch(
    "/{article_id}/status",
    response_model=ApiResponse[ArticleDetail],
    summary="修改文章发布状态",
)
async def update_article_status(
    article_id: Annotated[int, Path(ge=1)],
    payload: ArticleStatusUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    article = await article_service.update_article_status(db, article_id, payload.status)
    return success(article)
