"""图片上传接口测试。"""

from __future__ import annotations

from app.core.config import get_settings

PNG_BYTES = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
JPEG_BYTES = b"\xff\xd8\xff\xe0" + b"\x00" * 64
WEBP_BYTES = b"RIFF" + (64).to_bytes(4, "little") + b"WEBP" + b"\x00" * 64


async def test_upload_cover_then_access_static_file(client):
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("cover.png", PNG_BYTES, "image/png")},
        data={"purpose": "cover"},
    )
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["url"].startswith("/uploads/covers/")
    assert data["filename"].endswith(".png")
    assert data["content_type"] == "image/png"
    assert data["size"] == len(PNG_BYTES)

    # 文件真实落盘，且能通过静态挂载访问
    saved = get_settings().upload_path / "covers" / data["filename"]
    assert saved.is_file()
    assert saved.read_bytes() == PNG_BYTES

    response = await client.get(data["url"])
    assert response.status_code == 200
    assert response.content == PNG_BYTES


async def test_upload_article_webp(client):
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("image.webp", WEBP_BYTES, "image/webp")},
        data={"purpose": "article"},
    )
    assert response.status_code == 201, response.text
    data = response.json()["data"]
    assert data["url"].startswith("/uploads/articles/")
    assert data["content_type"] == "image/webp"


async def test_upload_rejects_unsupported_extension(client):
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("image.gif", PNG_BYTES, "image/gif")},
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40002


async def test_upload_rejects_fake_image(client):
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("fake.png", b"this is not an image", "image/png")},
    )
    assert response.status_code == 400
    assert response.json()["code"] == 40002


async def test_upload_rejects_content_extension_mismatch(client):
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("image.png", JPEG_BYTES, "image/png")},
    )
    assert response.status_code == 400
    assert "扩展名不符" in response.json()["message"]


async def test_upload_ignores_path_traversal_filename(client):
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("../../evil.png", PNG_BYTES, "image/png")},
        data={"purpose": "article"},
    )
    assert response.status_code == 201, response.text
    filename = response.json()["data"]["filename"]
    assert ".." not in filename
    assert "/" not in filename
    # 文件只可能落在 articles 目录中
    assert (get_settings().upload_path / "articles" / filename).is_file()


async def test_upload_rejects_too_large_file(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "max_upload_size_mb", 1)
    big_data = PNG_BYTES + b"\x00" * (1024 * 1024 + 10)
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("big.png", big_data, "image/png")},
    )
    assert response.status_code == 413
    assert response.json()["code"] == 41301


async def test_upload_invalid_purpose(client):
    response = await client.post(
        "/api/v1/admin/upload",
        files={"file": ("image.png", PNG_BYTES, "image/png")},
        data={"purpose": "banner"},
    )
    assert response.status_code == 422
    assert response.json()["code"] == 40001
