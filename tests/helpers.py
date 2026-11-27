"""测试用的数据构造辅助函数。"""

from __future__ import annotations

from typing import Any

from httpx import AsyncClient


async def create_category(
    client: AsyncClient,
    name: str = "后端开发",
    slug: str = "backend",
    **overrides: Any,
) -> dict:
    payload = {"name": name, "slug": slug, "description": "测试分类", "sort": 10}
    payload.update(overrides)
    response = await client.post("/api/v1/admin/categories", json=payload)
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def create_tag(
    client: AsyncClient, name: str = "Python", slug: str = "python"
) -> dict:
    response = await client.post(
        "/api/v1/admin/tags", json={"name": name, "slug": slug}
    )
    assert response.status_code == 201, response.text
    return response.json()["data"]


async def create_article(
    client: AsyncClient,
    *,
    title: str = "测试文章",
    slug: str = "test-article",
    content: str = "# 测试内容\n\n正文",
    summary: str | None = "测试摘要",
    cover: str | None = None,
    status: int = 0,
    category_id: int | None = None,
    tag_ids: list[int] | None = None,
    **overrides: Any,
) -> dict:
    payload: dict[str, Any] = {
        "title": title,
        "slug": slug,
        "summary": summary,
        "content": content,
        "cover": cover,
        "category_id": category_id,
        "tag_ids": tag_ids or [],
        "status": status,
    }
    payload.update(overrides)
    response = await client.post("/api/v1/admin/articles", json=payload)
    assert response.status_code == 201, response.text
    return response.json()["data"]
