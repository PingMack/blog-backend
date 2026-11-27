"""分类接口：前台公开接口 + 后台管理接口。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_admin_access
from app.database.session import get_db
from app.schemas.category import (
    CategoryCreate,
    CategoryDetailOut,
    CategoryOut,
    CategoryUpdate,
)
from app.schemas.common import ApiResponse, IdResult
from app.services import category_service
from app.utils.response import page_data, success

router = APIRouter(prefix="/categories", tags=["前台-分类"])
admin_router = APIRouter(
    prefix="/admin/categories",
    tags=["后台-分类"],
    dependencies=[Depends(require_admin_access)],
)


# ==================== 前台接口 ====================


@router.get("", response_model=ApiResponse[list[CategoryOut]], summary="分类列表")
async def list_categories(db: Annotated[AsyncSession, Depends(get_db)]):
    categories = await category_service.list_categories(db)
    return success(categories)


@router.get(
    "/{slug}",
    response_model=ApiResponse[CategoryDetailOut],
    summary="分类详情及该分类下的文章",
)
async def get_category(
    slug: Annotated[str, Path(min_length=1, max_length=50)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="页码")] = 1,
    page_size: Annotated[int, Query(ge=1, le=50, description="每页数量")] = 10,
):
    category, items, total = await category_service.get_category_detail(
        db, slug, page=page, page_size=page_size
    )
    payload = CategoryOut.model_validate(category).model_dump()
    payload["articles"] = page_data(items, total, page, page_size)
    return success(payload)


# ==================== 后台管理接口 ====================


@admin_router.get(
    "", response_model=ApiResponse[list[CategoryOut]], summary="后台分类列表"
)
async def admin_list_categories(db: Annotated[AsyncSession, Depends(get_db)]):
    categories = await category_service.list_categories(db)
    return success(categories)


@admin_router.post(
    "",
    response_model=ApiResponse[CategoryOut],
    status_code=201,
    summary="新增分类",
)
async def create_category(
    payload: CategoryCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    category = await category_service.create_category(db, payload)
    return success(category)


@admin_router.put(
    "/{category_id}",
    response_model=ApiResponse[CategoryOut],
    summary="修改分类",
)
async def update_category(
    category_id: Annotated[int, Path(ge=1)],
    payload: CategoryUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    category = await category_service.update_category(db, category_id, payload)
    return success(category)


@admin_router.delete(
    "/{category_id}",
    response_model=ApiResponse[IdResult],
    summary="删除分类（分类下的文章会保留，分类置空）",
)
async def delete_category(
    category_id: Annotated[int, Path(ge=1)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await category_service.delete_category(db, category_id)
    return success(IdResult(id=category_id), "删除成功")
