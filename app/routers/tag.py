"""标签接口：前台公开接口 + 后台管理接口。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import require_admin_access
from app.database.session import get_db
from app.schemas.common import ApiResponse, IdResult
from app.schemas.tag import TagCreate, TagDetailOut, TagOut, TagUpdate
from app.services import tag_service
from app.utils.response import page_data, success

router = APIRouter(prefix="/tags", tags=["前台-标签"])
admin_router = APIRouter(
    prefix="/admin/tags",
    tags=["后台-标签"],
    dependencies=[Depends(require_admin_access)],
)


# ==================== 前台接口 ====================


@router.get("", response_model=ApiResponse[list[TagOut]], summary="标签列表")
async def list_tags(db: Annotated[AsyncSession, Depends(get_db)]):
    tags = await tag_service.list_tags(db)
    return success(tags)


@router.get(
    "/{slug}",
    response_model=ApiResponse[TagDetailOut],
    summary="标签详情及该标签下的文章",
)
async def get_tag(
    slug: Annotated[str, Path(min_length=1, max_length=50)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: Annotated[int, Query(ge=1, description="页码")] = 1,
    page_size: Annotated[int, Query(ge=1, le=50, description="每页数量")] = 10,
):
    tag, items, total = await tag_service.get_tag_detail(
        db, slug, page=page, page_size=page_size
    )
    payload = TagOut.model_validate(tag).model_dump()
    payload["articles"] = page_data(items, total, page, page_size)
    return success(payload)


# ==================== 后台管理接口 ====================


@admin_router.get("", response_model=ApiResponse[list[TagOut]], summary="后台标签列表")
async def admin_list_tags(db: Annotated[AsyncSession, Depends(get_db)]):
    tags = await tag_service.list_tags(db)
    return success(tags)


@admin_router.post(
    "",
    response_model=ApiResponse[TagOut],
    status_code=201,
    summary="新增标签",
)
async def create_tag(
    payload: TagCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    tag = await tag_service.create_tag(db, payload)
    return success(tag)


@admin_router.put(
    "/{tag_id}",
    response_model=ApiResponse[TagOut],
    summary="修改标签",
)
async def update_tag(
    tag_id: Annotated[int, Path(ge=1)],
    payload: TagUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    tag = await tag_service.update_tag(db, tag_id, payload)
    return success(tag)


@admin_router.delete(
    "/{tag_id}",
    response_model=ApiResponse[IdResult],
    summary="删除标签（文章保留，仅删除关联）",
)
async def delete_tag(
    tag_id: Annotated[int, Path(ge=1)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    await tag_service.delete_tag(db, tag_id)
    return success(IdResult(id=tag_id), "删除成功")
