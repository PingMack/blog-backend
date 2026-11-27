"""图片文件校验：根据文件头（魔数）判断真实类型，不信任扩展名。"""

from __future__ import annotations

# 允许的扩展名 -> 真实类型
ALLOWED_EXTENSIONS: dict[str, str] = {
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".png": "png",
    ".webp": "webp",
}

IMAGE_CONTENT_TYPES: dict[str, str] = {
    "jpeg": "image/jpeg",
    "png": "image/png",
    "webp": "image/webp",
}

# 读取文件头部字节数即可判断
HEADER_SIZE = 16


def detect_image_type(header: bytes) -> str | None:
    """根据文件头返回 jpeg/png/webp，无法识别时返回 None。"""
    if header.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "webp"
    return None
