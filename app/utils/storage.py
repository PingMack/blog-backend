"""图片目录管理。"""

from __future__ import annotations

from pathlib import Path

# 两种用途对应的子目录
PURPOSE_DIRS: dict[str, str] = {
    "cover": "covers",
    "article": "articles",
}


def ensure_upload_dirs(upload_path: Path) -> None:
    """创建上传根目录及子目录（幂等，不会删除已有文件）。"""
    for subdir in PURPOSE_DIRS.values():
        (upload_path / subdir).mkdir(parents=True, exist_ok=True)
