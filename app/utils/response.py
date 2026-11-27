"""统一 API 响应构造工具。"""

from __future__ import annotations

from typing import Any


def success(data: Any = None, message: str = "success") -> dict[str, Any]:
    """成功响应：{"code": 0, "message": "success", "data": ...}"""
    return {"code": 0, "message": message, "data": data}


def page_data(
    items: list[Any],
    total: int,
    page: int,
    page_size: int,
) -> dict[str, Any]:
    """分页数据体，放在 success() 的 data 字段中。"""
    pages = (total + page_size - 1) // page_size if total else 0
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": pages,
    }
