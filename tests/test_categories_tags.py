"""分类和标签接口测试。"""

from __future__ import annotations

from tests.helpers import create_article, create_category, create_tag


async def test_category_crud_and_conflicts(client):
    category = await create_category(client, "后端开发", "backend", sort=5)

    response = await client.get("/api/v1/categories")
    assert response.status_code == 200
    assert [item["slug"] for item in response.json()["data"]] == ["backend"]

    # 名称/slug 冲突
    response = await client.post(
        "/api/v1/admin/categories",
        json={"name": "后端开发", "slug": "other"},
    )
    assert response.status_code == 409
    response = await client.post(
        "/api/v1/admin/categories",
        json={"name": "其他", "slug": "backend"},
    )
    assert response.status_code == 409

    # 修改
    response = await client.put(
        f"/api/v1/admin/categories/{category['id']}",
        json={"name": "服务端开发", "sort": 1},
    )
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "服务端开发"
    assert response.json()["data"]["sort"] == 1
    assert response.json()["data"]["slug"] == "backend"

    # 删除
    response = await client.delete(f"/api/v1/admin/categories/{category['id']}")
    assert response.status_code == 200
    assert response.json()["data"]["id"] == category["id"]
    assert (await client.get("/api/v1/categories")).json()["data"] == []


async def test_category_detail_returns_only_published_articles(client):
    category = await create_category(client)
    await create_article(
        client, title="已发布", slug="published-one", status=1, category_id=category["id"]
    )
    await create_article(
        client, title="草稿", slug="draft-one", status=0, category_id=category["id"]
    )

    response = await client.get("/api/v1/categories/backend")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["slug"] == "backend"
    assert data["articles"]["total"] == 1
    assert data["articles"]["items"][0]["slug"] == "published-one"

    assert (await client.get("/api/v1/categories/nope")).status_code == 404


async def test_delete_category_keeps_articles(client):
    category = await create_category(client)
    article = await create_article(
        client, slug="keep-me", status=1, category_id=category["id"]
    )

    response = await client.delete(f"/api/v1/admin/categories/{category['id']}")
    assert response.status_code == 200

    # 文章仍然存在，但分类被置空
    response = await client.get(f"/api/v1/admin/articles/{article['id']}")
    assert response.status_code == 200
    assert response.json()["data"]["category"] is None
    assert response.json()["data"]["title"] == article["title"]


async def test_tag_crud_detail_and_delete_links(client):
    tag = await create_tag(client, "Python", "python")
    article = await create_article(
        client, slug="tagged-post", status=1, tag_ids=[tag["id"]]
    )

    # 列表
    response = await client.get("/api/v1/tags")
    assert [item["slug"] for item in response.json()["data"]] == ["python"]

    # 冲突
    assert (
        await client.post(
            "/api/v1/admin/tags", json={"name": "Python", "slug": "python2"}
        )
    ).status_code == 409
    assert (
        await client.post(
            "/api/v1/admin/tags", json={"name": "Python2", "slug": "python"}
        )
    ).status_code == 409

    # 详情包含关联文章
    response = await client.get("/api/v1/tags/python")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["name"] == "Python"
    assert data["articles"]["total"] == 1
    assert data["articles"]["items"][0]["slug"] == "tagged-post"

    # 修改
    response = await client.put(
        f"/api/v1/admin/tags/{tag['id']}", json={"name": "Python 3"}
    )
    assert response.status_code == 200
    assert response.json()["data"]["name"] == "Python 3"

    # 删除标签：文章保留，关联被清除
    response = await client.delete(f"/api/v1/admin/tags/{tag['id']}")
    assert response.status_code == 200
    response = await client.get(f"/api/v1/admin/articles/{article['id']}")
    assert response.json()["data"]["tags"] == []
    assert (await client.get("/api/v1/tags/python")).status_code == 404


async def test_admin_tag_and_category_lists(client):
    await create_category(client, "分类A", "cat-a")
    await create_category(client, "分类B", "cat-b", sort=-1)
    await create_tag(client, "标签A", "tag-a")

    categories = (await client.get("/api/v1/admin/categories")).json()["data"]
    # 按 sort 升序，cat-b 的 sort=-1 排在最前
    assert [item["slug"] for item in categories] == ["cat-b", "cat-a"]
    tags = (await client.get("/api/v1/admin/tags")).json()["data"]
    assert [item["slug"] for item in tags] == ["tag-a"]
