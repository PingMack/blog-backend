"""后台接口访问限制测试。"""

from __future__ import annotations

from app.core.config import get_settings


async def test_admin_allowed_when_whitelist_empty(client):
    response = await client.get("/api/v1/admin/articles")
    assert response.status_code == 200


async def test_admin_blocked_when_ip_not_allowed(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_allowed_networks", "10.0.0.0/8")
    monkeypatch.setattr(get_settings(), "trust_proxy_headers", False)

    response = await client.get("/api/v1/admin/articles")
    assert response.status_code == 403
    body = response.json()
    assert body["code"] == 40301
    assert "内网" in body["message"]

    # 前台接口不受影响
    response = await client.get("/api/v1/articles")
    assert response.status_code == 200


async def test_admin_allowed_via_forwarded_tailscale_ip(client, monkeypatch):
    monkeypatch.setattr(get_settings(), "admin_allowed_networks", "100.64.0.0/10")
    monkeypatch.setattr(get_settings(), "trust_proxy_headers", True)

    # 不带转发头：客户端是 127.0.0.1，不在 Tailscale 网段
    response = await client.get("/api/v1/admin/articles")
    assert response.status_code == 403

    # 带 Tailscale 转发头：允许访问
    response = await client.get(
        "/api/v1/admin/articles",
        headers={"X-Forwarded-For": "100.100.20.30, 127.0.0.1"},
    )
    assert response.status_code == 200


async def test_invalid_whitelist_fails_closed(client, monkeypatch):
    # 配置了但格式非法时，必须拒绝访问而不是放开
    monkeypatch.setattr(get_settings(), "admin_allowed_networks", "not-a-cidr")
    response = await client.get("/api/v1/admin/articles")
    assert response.status_code == 403
    assert response.json()["code"] == 40301
