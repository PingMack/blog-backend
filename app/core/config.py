"""环境配置：所有可变配置都从环境变量 / .env 读取，禁止硬编码密码。"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus, urlparse

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ 目录（app/core/config.py 往上三层）
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """应用配置。

    字段名会自动映射到同名环境变量（不区分大小写），
    例如 mysql_host 读取 MYSQL_HOST。
    """

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 应用
    app_name: str = "个人技术博客后端"
    app_version: str = "1.0.0"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # MySQL
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "personal_blog"
    # 可选：完整连接串。留空时根据上面的 MySQL_* 自动拼接。
    # 测试时可通过 DATABASE_URL=sqlite+aiosqlite:///./test.db 切换数据库。
    database_url: str | None = None
    db_echo: bool = False

    # 图片上传
    upload_dir: str = "uploads"
    image_base_url: str = "/uploads"
    max_upload_size_mb: int = Field(default=5, ge=1, le=100)
    serve_uploads: bool = True

    # 后台接口访问控制
    admin_allowed_networks: str = ""
    trust_proxy_headers: bool = False

    # 前端跨域
    cors_origins: str = ""

    @property
    def sqlalchemy_database_url(self) -> str:
        """返回 SQLAlchemy 异步连接串。"""
        if self.database_url:
            return self.database_url

        # 密码中可能含有 @、: 等特殊字符，需要 URL 编码
        user = quote_plus(self.mysql_user)
        password = quote_plus(self.mysql_password)
        return (
            f"mysql+asyncmy://{user}:{password}@"
            f"{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"
        )

    @property
    def upload_path(self) -> Path:
        """图片根目录的绝对路径。

        相对路径统一相对于 backend/ 目录，保证 Windows 和 Linux 行为一致。
        """
        path = Path(self.upload_dir).expanduser()
        if not path.is_absolute():
            path = PROJECT_ROOT / path
        return path.resolve()

    @property
    def upload_mount_path(self) -> str:
        """FastAPI 本地挂载静态文件时使用的 URL 前缀。"""
        path = urlparse(self.image_base_url).path.rstrip("/")
        if not path or path == "/":
            return "/uploads"
        if not path.startswith("/"):
            path = "/" + path
        return path

    @property
    def admin_network_list(self) -> list[str]:
        return [item.strip() for item in self.admin_allowed_networks.split(",") if item.strip()]

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    """缓存配置对象，避免每次请求都重新读取 .env。"""
    return Settings()
