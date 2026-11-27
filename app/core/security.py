"""后台管理接口的访问限制。

第一版没有登录认证，因此**不能**把 /api/v1/admin 直接暴露到公网。
这里提供两层保护：

1. Nginx 层：只允许 Tailscale 网段访问 /api/v1/admin（见 deploy/nginx-blog.conf.example）。
2. 应用层：通过 ADMIN_ALLOWED_NETWORKS 配置允许的 IP 网段，默认留空（本地开发）。

生产环境建议两层都配置。应用层限制只是补充，不能替代 Nginx/防火墙。
"""

from __future__ import annotations

import ipaddress
import logging
from functools import lru_cache

from fastapi import Request

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError

logger = logging.getLogger(__name__)


@lru_cache(maxsize=32)
def parse_networks(raw: str) -> tuple[ipaddress.IPv4Network | ipaddress.IPv6Network, ...]:
    """把逗号分隔的 CIDR 字符串解析为网段列表，非法项会被忽略并记录警告。"""
    networks = []
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        try:
            networks.append(ipaddress.ip_network(item, strict=False))
        except ValueError:
            logger.warning("ADMIN_ALLOWED_NETWORKS 中存在非法网段：%s", item)
            continue
    return tuple(networks)


def resolve_client_ip(request: Request) -> str | None:
    """获取客户端 IP。

    只有在已部署到反向代理之后才开启 TRUST_PROXY_HEADERS，
    否则客户端可以伪造 X-Forwarded-For。
    """
    settings = get_settings()
    if settings.trust_proxy_headers:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
    return request.client.host if request.client else None


async def require_admin_access(request: Request) -> None:
    """后台路由依赖：校验访问来源是否在白名单网段内。

    ADMIN_ALLOWED_NETWORKS 为空时不限制（适合本地开发）。
    """
    settings = get_settings()
    raw_config = settings.admin_allowed_networks.strip()
    if not raw_config:
        # 本地开发：未配置白名单时不限制
        return

    networks = parse_networks(raw_config)
    if not networks:
        # 配置了但全部非法时拒绝访问（fail closed），避免误配置导致后台暴露
        logger.error("ADMIN_ALLOWED_NETWORKS 配置无效：%s", raw_config)
        raise ForbiddenError("后台访问白名单配置无效，已拒绝访问")

    raw_ip = resolve_client_ip(request)
    if not raw_ip:
        raise ForbiddenError("无法识别访问来源，管理接口仅允许内网访问")

    try:
        address = ipaddress.ip_address(raw_ip)
    except ValueError as exc:
        raise ForbiddenError("管理接口仅允许内网访问，请通过 Tailscale 访问") from exc

    # 处理 ::ffff:127.0.0.1 这类 IPv4-mapped IPv6 地址
    if address.version == 6 and address.ipv4_mapped is not None:
        address = address.ipv4_mapped

    if not any(address in network for network in networks):
        raise ForbiddenError("管理接口仅允许内网访问，请通过 Tailscale 访问")
