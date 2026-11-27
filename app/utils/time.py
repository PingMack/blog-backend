"""时间工具。

数据库统一保存 **UTC 的 naive datetime**（不带时区），避免 MySQL DATETIME
在 Windows 本地和 Linux 服务器上出现时区差异。
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """返回当前 UTC 时间（naive，无时区信息）。"""
    return datetime.now(timezone.utc).replace(tzinfo=None)
