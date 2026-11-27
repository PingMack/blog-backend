"""图片上传业务逻辑：校验真实类型、限制大小、随机文件名、本地落盘。"""

from __future__ import annotations

from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.exceptions import FileTooLargeError, UploadError
from app.schemas.upload import UploadOut
from app.utils.image import (
    ALLOWED_EXTENSIONS,
    HEADER_SIZE,
    IMAGE_CONTENT_TYPES,
    detect_image_type,
)
from app.utils.storage import PURPOSE_DIRS, ensure_upload_dirs

CHUNK_SIZE = 1024 * 1024  # 1MB


async def _read_limited(file: UploadFile, max_bytes: int) -> bytes:
    """分块读取文件，超过大小限制立即报错，避免一次性读入超大文件。"""
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await file.read(CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise FileTooLargeError(
                f"图片大小不能超过 {max_bytes // (1024 * 1024)}MB"
            )
        chunks.append(chunk)
    return b"".join(chunks)


def _write_file(target: Path, data: bytes) -> None:
    target.write_bytes(data)


async def save_image(file: UploadFile, purpose: str) -> UploadOut:
    """保存上传图片并返回访问 URL。

    purpose: cover -> uploads/covers，article -> uploads/articles
    """
    settings = get_settings()

    if purpose not in PURPOSE_DIRS:
        raise UploadError("图片用途只能是 cover 或 article")

    original_name = file.filename or ""
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise UploadError("仅支持 jpg、jpeg、png、webp 格式的图片")

    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    data = await _read_limited(file, max_bytes)
    if not data:
        raise UploadError("上传文件为空")

    # 根据文件头判断真实类型，与扩展名交叉校验
    detected_type = detect_image_type(data[:HEADER_SIZE])
    if detected_type is None:
        raise UploadError("文件内容不是有效的图片")
    if detected_type != ALLOWED_EXTENSIONS[extension]:
        raise UploadError("文件内容与扩展名不符")

    target_dir = settings.upload_path / PURPOSE_DIRS[purpose]
    await run_in_threadpool(ensure_upload_dirs, settings.upload_path)

    # 使用随机文件名，完全不使用用户提供的文件名，避免路径穿越和重名覆盖
    filename = f"{uuid4().hex}{extension}"
    target_path = target_dir / filename
    await run_in_threadpool(_write_file, target_path, data)

    base_url = settings.image_base_url.rstrip("/")
    url = f"{base_url}/{PURPOSE_DIRS[purpose]}/{filename}"

    return UploadOut(
        url=url,
        filename=filename,
        size=len(data),
        content_type=IMAGE_CONTENT_TYPES[detected_type],
    )
