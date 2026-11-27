"""图片上传响应模型。"""

from __future__ import annotations

from pydantic import BaseModel


class UploadOut(BaseModel):
    url: str
    filename: str
    size: int
    content_type: str
