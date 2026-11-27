"""scripts 目录共用的小工具（不参与应用运行时）。"""

from __future__ import annotations

import sys
from urllib.parse import urlsplit, urlunsplit


def configure_console_encoding() -> None:
    """让 Windows 上的中文输出稳定为 UTF-8。

    直接运行时 Python 使用控制台编码，在 Git Bash / 管道中可能把中文显示成乱码；
    统一改为 UTF-8 后，Windows 与 Linux 的行为一致。
    """
    if sys.platform != "win32":
        return
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is None:
            continue
        try:
            reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass


def mask_database_url(url: str) -> str:
    """隐藏数据库连接串中的密码，便于安全地打印连接信息。

    例如：
        mysql+asyncmy://blog:secret@127.0.0.1:3306/personal_blog
        -> mysql+asyncmy://blog:***@127.0.0.1:3306/personal_blog
    """
    parts = urlsplit(url)
    if parts.password is None:
        # 例如 SQLite，没有用户名和密码
        return url

    host = parts.hostname or ""
    if ":" in host:  # IPv6 地址需要加方括号
        host = f"[{host}]"

    netloc = f"{parts.username or ''}:***@{host}"
    if parts.port is not None:
        netloc += f":{parts.port}"

    return urlunsplit(
        (parts.scheme, netloc, parts.path, parts.query, parts.fragment)
    )
