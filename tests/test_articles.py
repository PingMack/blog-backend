"""文章接口测试：CRUD、筛选、分页、阅读量、状态切换。"""

from __future__ import annotations

from tests.helpers import create_article, create_category, create_tag


async def test_article_full_flow(client):
    category = await create_category(client)
    tag_python = await create_tag(client, "Python", "python")
    tag_fastapi = await create_tag(client, "FastAPI", "fastapi")

    draft = await create_article(
        client,
        title="第一篇测试文章",
        slug="first-post",
        content="# 你好\n\n这是正文",
        cover="/uploads/covers/test.webp",
        status=0,
        category_id=category["id"],
        tag_ids=[tag_python["id"]],
    )
    assert draft["status"] == 0
    assert draft["published_at"] is None

    # 前台看不到草稿
    response = await client.get("/api/v1/articles")
    assert response.status_code == 200
    assert response.json()["data"]["total"] == 0

    # 草稿详情也查不到
    response = await client.get("/api/v1/articles/first-post")
    assert response.status_code == 404
    assert response.json()["code"] == 40401

    # 发布后设置发布时间
    response = await client.patch(
        f"/api/v1/admin/articles/{draft['id']}/status", json={"status": 1}
    )
    assert response.status_code == 200
    published = response.json()["data"]
    assert published["status"] == 1
    assert published["published_at"] is not None

    # 前台列表
    response = await client.get("/api/v1/articles")
    body = response.json()
    assert body["code"] == 0
    data = body["data"]
    assert data["total"] == 1
    assert data["pages"] == 1
    item = data["items"][0]
    assert item["slug"] == "first-post"
    assert item["category"]["slug"] == "backend"
    assert [tag["slug"] for tag in item["tags"]] == ["python"]
    assert "content" not in item  # 列表不返回正文

    # 按分类 / 标签 / 关键词筛选
    assert (await client.get("/api/v1/articles", params={"category": "backend"})).json()["data"]["total"] == 1
    assert (await client.get("/api/v1/articles", params={"tag": "python"})).json()["data"]["total"] == 1
    assert (await client.get("/api/v1/articles", params={"tag": "fastapi"})).json()["data"]["total"] == 0
    assert (await client.get("/api/v1/articles", params={"keyword": "测试"})).json()["data"]["total"] == 1
    assert (await client.get("/api/v1/articles", params={"keyword": "不存在"})).json()["data"]["total"] == 0

    # 分类/标签不存在时返回 404
    assert (await client.get("/api/v1/articles", params={"category": "nope"})).status_code == 404
    assert (await client.get("/api/v1/articles", params={"tag": "nope"})).status_code == 404

    # 详情：返回正文，阅读次数累加
    response = await client.get("/api/v1/articles/first-post")
    detail = response.json()["data"]
    assert detail["content"].startswith("# 你好")
    assert detail["view_count"] == 1
    detail = (await client.get("/api/v1/articles/first-post")).json()["data"]
    assert detail["view_count"] == 2

    # 修改文章：只传部分字段，其他字段保持原值
    response = await client.put(
        f"/api/v1/admin/articles/{draft['id']}",
        json={"title": "修改后的标题", "tag_ids": [tag_fastapi["id"]]},
    )
    assert response.status_code == 200
    updated = response.json()["data"]
    assert updated["title"] == "修改后的标题"
    assert updated["content"].startswith("# 你好")
    assert updated["category"]["slug"] == "backend"
    assert [tag["slug"] for tag in updated["tags"]] == ["fastapi"]

    # 后台列表能看到已发布文章
    response = await client.get("/api/v1/admin/articles", params={"status": 1})
    assert response.json()["data"]["total"] == 1

    # 删除文章
    response = await client.delete(f"/api/v1/admin/articles/{draft['id']}")
    assert response.status_code == 200
    assert response.json()["data"]["id"] == draft["id"]
    assert (await client.get("/api/v1/articles/first-post")).status_code == 404

    # 删除后标签详情不再包含该文章
    tag_detail = await client.get("/api/v1/tags/fastapi")
    assert tag_detail.json()["data"]["articles"]["total"] == 0


async def test_duplicate_slug_returns_409(client):
    await create_article(client, slug="duplicate-slug")

    response = await client.post(
        "/api/v1/admin/articles",
        json={"title": "重复", "slug": "duplicate-slug", "content": "内容"},
    )
    assert response.status_code == 409
    body = response.json()
    assert body["code"] == 40901
    assert body["data"] is None


async def test_update_explicit_null_status_returns_400(client):
    article = await create_article(client)
    response = await client.put(
        f"/api/v1/admin/articles/{article['id']}", json={"status": None}
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40001


async def test_validation_error_uses_envelope(client):
    response = await client.post("/api/v1/admin/articles", json={"title": ""})
    assert response.status_code == 422
    body = response.json()
    assert body["code"] == 40001
    assert body["data"] is None
    assert "参数校验失败" in body["message"]


async def test_missing_article_returns_404_envelope(client):
    response = await client.get("/api/v1/articles/not-exist")
    assert response.status_code == 404
    body = response.json()
    assert body["code"] == 40401
    assert body["message"] == "文章不存在"
    assert body["data"] is None


async def test_publish_time_is_kept_when_unpublishing(client):
    article = await create_article(client, status=1)
    first_published_at = article["published_at"]
    assert first_published_at is not None

    response = await client.patch(
        f"/api/v1/admin/articles/{article['id']}/status", json={"status": 0}
    )
    assert response.status_code == 200
    assert response.json()["data"]["status"] == 0
    # 取消发布不清空历史发布时间
    assert response.json()["data"]["published_at"] == first_published_at

    # 重新发布不会覆盖第一次发布时间
    response = await client.patch(
        f"/api/v1/admin/articles/{article['id']}/status", json={"status": 1}
    )
    assert response.json()["data"]["published_at"] == first_published_at


async def test_admin_pagination_and_keyword_filter(client):
    for index in range(3):
        await create_article(
            client,
            title=f"分页文章 {index}",
            slug=f"page-{index}",
            status=1 if index < 2 else 0,
        )

    response = await client.get(
        "/api/v1/admin/articles", params={"page": 1, "page_size": 2}
    )
    data = response.json()["data"]
    assert data["total"] == 3
    assert data["pages"] == 2
    assert len(data["items"]) == 2

    response = await client.get(
        "/api/v1/admin/articles", params={"page": 2, "page_size": 2}
    )
    assert len(response.json()["data"]["items"]) == 1

    response = await client.get("/api/v1/admin/articles", params={"keyword": "分页文章 1"})
    assert response.json()["data"]["total"] == 1

    response = await client.get("/api/v1/admin/articles", params={"status": 0})
    assert response.json()["data"]["total"] == 1


async def test_invalid_category_or_tag_on_create(client):
    response = await client.post(
        "/api/v1/admin/articles",
        json={
            "title": "非法分类",
            "slug": "bad-category",
            "content": "内容",
            "category_id": 999,
        },
    )
    assert response.status_code == 404

    response = await client.post(
        "/api/v1/admin/articles",
        json={
            "title": "非法标签",
            "slug": "bad-tag",
            "content": "内容",
            "tag_ids": [999],
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40001
