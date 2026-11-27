"""图片上传接口（仅后台）。"""

from __future__ import annotations

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, File, Form, UploadFile

from app.core.security import require_admin_access
from app.schemas.common import ApiResponse
from app.schemas.upload import UploadOut
from app.services import upload_service
from app.utils.response import success

admin_router = APIRouter(
    prefix="/admin/upload",
    tags=["后台-图片上传"],
    dependencies=[Depends(require_admin_access)],
)


@admin_router.post(
    "",
    response_model=ApiResponse[UploadOut],
    status_code=201,
    summary="上传图片（封面或正文图片）",
)
async def upload_image(
    file: Annotated[UploadFile, File(description="图片文件，最大 5MB")],
    purpose: Annotated[
        Literal["cover", "article"],
        Form(description="cover 保存到 covers 目录，article 保存到 articles 目录"),
    ] = "article",
):
    result = await upload_service.save_image(file, purpose)
    return success(result)
