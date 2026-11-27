"""文章归档接口。"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.archive import ArchiveMonth
from app.schemas.common import ApiResponse
from app.services import archive_service
from app.utils.response import success

router = APIRouter(prefix="/archives", tags=["前台-归档"])


@router.get(
    "",
    response_model=ApiResponse[list[ArchiveMonth]],
    summary="按年月归档已发布文章",
)
async def list_archives(db: Annotated[AsyncSession, Depends(get_db)]):
    archives = await archive_service.get_archives(db)
    return success(archives)
