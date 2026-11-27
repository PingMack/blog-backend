"""文章归档接口测试。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import update

from app.models import BlogArticle
from tests.helpers import create_article


async def test_archives_group_by_year_month(client, session):
    article_a = await create_article(client, slug="archive-a", status=1)
    article_b = await create_article(client, slug="archive-b", status=1)
    await create_article(client, slug="archive-draft", status=0)

    # 直接修改发布时间，构造跨年月的数据
    await session.execute(
        update(BlogArticle)
        .where(BlogArticle.id == article_a["id"])
        .values(published_at=datetime(2024, 1, 15, 8, 0, 0))
    )
    await session.execute(
        update(BlogArticle)
        .where(BlogArticle.id == article_b["id"])
        .values(published_at=datetime(2025, 3, 5, 12, 30, 0))
    )
    await session.commit()

    response = await client.get("/api/v1/archives")
    assert response.status_code == 200
    data = response.json()["data"]

    assert [(item["year"], item["month"]) for item in data] == [(2025, 3), (2024, 1)]
    assert [item["count"] for item in data] == [1, 1]
    assert data[0]["articles"][0]["slug"] == "archive-b"
    assert data[1]["articles"][0]["slug"] == "archive-a"


async def test_archives_empty(client):
    response = await client.get("/api/v1/archives")
    assert response.status_code == 200
    assert response.json()["data"] == []
