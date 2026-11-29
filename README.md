# 个人技术博客后端（FastAPI）

个人技术博客的 Python FastAPI 后端。第一版只做文章、分类、标签、归档和图片上传，不包含用户登录、评论、点赞等功能。

## 目录

- [功能概览](#功能概览)
- [技术栈](#技术栈)
- [项目结构](#项目结构)
- [一、Windows 本地开发](#一windows-本地开发)
  - [1. 环境准备](#1-环境准备)
  - [2. 安装依赖](#2-安装依赖)
  - [3. 创建 MySQL 数据库（第一步）](#3-创建-mysql-数据库第一步)
  - [4. 配置 .env](#4-配置-env)
  - [5. 初始化数据表（第二步）](#5-初始化数据表第二步)
  - [6. 启动 FastAPI](#6-启动-fastapi)
- [二、API 说明](#二api-说明)
  - [统一响应格式](#统一响应格式)
  - [接口清单](#接口清单)
  - [分页与筛选](#分页与筛选)
- [三、图片上传与访问](#三图片上传与访问)
- [四、运行测试](#四运行测试)
- [五、Linux ECS 部署](#五linux-ecs-部署)
  - [1. 准备目录和代码](#1-准备目录和代码)
  - [2. 部署脚本](#2-部署脚本)
  - [3. systemd 服务](#3-systemd-服务)
  - [4. Nginx 反向代理](#4-nginx-反向代理)
  - [5. 后台接口安全（Tailscale）](#5-后台接口安全tailscale)
  - [6. Podman 部署（可选）](#6-podman-部署可选)
- [六、数据备份与恢复](#六数据备份与恢复)
- [七、数据库结构升级（Alembic，可选）](#七数据库结构升级alembic可选)
- [八、常见问题](#八常见问题)

---

## 功能概览

- 文章：前台列表/详情、后台增删改查、草稿与发布状态切换、阅读量统计
- 分类：CRUD、分类下文章查询
- 标签：CRUD、多标签关联、标签下文章查询
- 归档：按发布时间的年月归档
- 搜索：按标题关键词搜索
- 图片：封面和 Markdown 正文图片上传、真实类型校验、本地磁盘存储、静态访问
- 统一 `{code, message, data}` 响应格式和全局异常处理
- 后台接口访问白名单（可选）+ Nginx/Tailscale 部署建议

## 技术栈

- Python 3.11+
- FastAPI + Uvicorn
- MySQL 8.0
- SQLAlchemy 2.x（异步）+ AsyncSession
- asyncmy
- Pydantic v2 + pydantic-settings
- pytest + httpx + aiosqlite（仅测试）

## 项目结构

```text
backend/
├── app/
│   ├── main.py                 # 应用入口，注册路由/异常/静态目录
│   ├── core/
│   │   ├── config.py           # 环境变量配置
│   │   ├── exceptions.py       # 统一异常和异常处理器
│   │   └── security.py         # 后台接口 IP 白名单
│   ├── database/
│   │   ├── base.py             # DeclarativeBase、时间戳 Mixin
│   │   └── session.py          # 异步引擎、AsyncSession、get_db
│   ├── models/                 # SQLAlchemy ORM 模型（4 张表）
│   │   ├── article.py
│   │   ├── category.py
│   │   └── tag.py
│   ├── schemas/                # Pydantic 请求/响应模型
│   ├── repositories/           # 数据库查询与写入
│   ├── services/               # 业务逻辑
│   ├── routers/                # HTTP 路由
│   └── utils/                  # 时间、响应、图片校验、目录工具
├── uploads/
│   ├── covers/                 # 文章封面
│   └── articles/               # Markdown 正文图片
├── scripts/
│   ├── create_database.sql     # 创建数据库（可选）
│   ├── init_db.py              # 创建四张数据表（幂等）
│   └── init_data.py            # 示例分类/标签/文章（幂等）
├── docs/
│   └── API.md                  # 接口文档（全部接口、参数、示例）
├── tests/                      # pytest 测试（SQLite，不依赖 MySQL）
├── deploy/
│   ├── nginx-blog.conf.example # Nginx 配置示例
│   ├── blog-backend.service    # systemd 服务示例
│   └── Containerfile           # 可选：Podman/Docker 镜像
├── .env.example
├── requirements.txt
├── requirements-dev.txt
├── deploy.sh
└── README.md
```

分层职责：

| 目录 | 职责 |
| --- | --- |
| `routers` | 接收 HTTP 请求、参数校验、返回统一响应 |
| `schemas` | Pydantic 请求/响应模型 |
| `services` | 业务规则、事务提交、异常转换 |
| `repositories` | 只做数据库查询和写入 |
| `models` | SQLAlchemy ORM 模型 |
| `database` | 数据库连接和 Session 管理 |
| `core` | 配置、异常、访问控制 |
| `utils` | 通用工具 |

---

## 一、Windows 本地开发

### 1. 环境准备

- 安装 **Python 3.11 或更高版本**：`python --version`
- 安装 **MySQL 8.0**，并启动 MySQL 服务
- 确认 `mysql` 客户端可用（或使用 Navicat / DataGrip 等工具）

### 2. 安装依赖

在 `backend/` 目录下打开 PowerShell 或 CMD：

```powershell
# 创建虚拟环境（如果还没有 .venv）
python -m venv .venv

# 激活虚拟环境（PowerShell）
.venv\Scripts\Activate.ps1
# 如果使用 CMD：.venv\Scripts\activate.bat
# Git Bash：source .venv/Scripts/activate

# 安装依赖
python -m pip install --upgrade pip
pip install -r requirements.txt
```

也可以使用 uv：

```powershell
uv sync
# 或
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
```

开发/测试还需要：

```powershell
pip install -r requirements-dev.txt
```

### 3. 创建 MySQL 数据库（第一步）

**创建数据库**和**创建数据表**是两个独立步骤。

方式一：执行 SQL 文件

```powershell
mysql -u root -p < scripts/create_database.sql
```

方式二：进入 MySQL 手动执行

```sql
CREATE DATABASE IF NOT EXISTS `personal_blog`
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;
```

建议同时创建专用账号（密码请自行替换），并只授予该数据库权限：

```sql
CREATE USER IF NOT EXISTS 'blog'@'localhost' IDENTIFIED BY '你的强密码';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, ALTER, INDEX, REFERENCES
  ON `personal_blog`.* TO 'blog'@'localhost';
FLUSH PRIVILEGES;
```

### 4. 配置 .env

复制示例文件并填写真实配置：

```powershell
Copy-Item .env.example .env
```

`.env` 关键配置：

```dotenv
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=blog
MYSQL_PASSWORD=你的数据库密码
MYSQL_DATABASE=personal_blog

UPLOAD_DIR=uploads
IMAGE_BASE_URL=/uploads
MAX_UPLOAD_SIZE_MB=5
SERVE_UPLOADS=true

# 本地开发留空，不限制后台接口来源
ADMIN_ALLOWED_NETWORKS=
TRUST_PROXY_HEADERS=false
```

> `.env` 包含数据库密码，已在 `.gitignore` 中忽略，**不要提交到 Git**。

### 5. 初始化数据表（第二步）

```powershell
python scripts/init_db.py
```

该脚本会：

- 测试数据库连接
- 创建 `blog_article`、`blog_category`、`blog_tag`、`blog_article_tag` 四张表
- 创建 `uploads/covers` 和 `uploads/articles` 目录
- **不会删除或覆盖已有表和数据**，重复执行是安全的

可选：写入示例数据（3 个分类、6 个标签、5 篇文章，其中 1 篇草稿）

```powershell
python scripts/init_data.py
```

- 自动建立文章与标签的关联，共 10 条
- 按 `slug` / `name` 判断是否已存在，重复执行不会产生重复数据
- 已存在的文章会**整篇跳过**，不会覆盖你修改过的标题或正文

验证表和数据（Linux / Windows 均可执行）：

```sql
USE personal_blog;

-- 四张表是否都存在（应返回 4 行）
SELECT table_name FROM information_schema.tables
WHERE table_schema = 'personal_blog'
  AND table_name IN ('blog_article', 'blog_category', 'blog_tag', 'blog_article_tag');

-- 各表数据量
SELECT 'blog_article' AS table_name, COUNT(*) AS row_count FROM blog_article
UNION ALL SELECT 'blog_category', COUNT(*) FROM blog_category
UNION ALL SELECT 'blog_tag', COUNT(*) FROM blog_tag
UNION ALL SELECT 'blog_article_tag', COUNT(*) FROM blog_article_tag;
```

> 应用启动时**不会**自动建表，必须显式执行 `init_db.py`。

### 6. 启动 FastAPI

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

或者：

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

访问：

- Swagger 文档：<http://127.0.0.1:8000/docs>
- ReDoc：<http://127.0.0.1:8000/redoc>
- 健康检查：<http://127.0.0.1:8000/api/v1/health>
- 离线接口文档：[docs/API.md](docs/API.md)

---

## 二、API 说明

所有接口统一前缀 `/api/v1`。

### 统一响应格式

成功：

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

失败：

```json
{
  "code": 40001,
  "message": "参数校验失败：title: String should have at least 1 character",
  "data": null
}
```

HTTP 状态码保持语义正确，不会把所有异常都返回 200。

| HTTP 状态码 | 业务 code | 含义 |
| --- | --- | --- |
| 400 | 40001 | 参数/业务校验失败 |
| 400 | 40002 | 上传文件格式错误 |
| 403 | 40301 | 后台接口访问来源不允许 |
| 404 | 40401 | 资源不存在 |
| 409 | 40901 | 唯一约束冲突（slug/名称重复） |
| 413 | 41301 | 上传文件过大 |
| 422 | 40001 | Pydantic 参数校验失败 |
| 500 | 50001 | 服务器内部错误 |

### 接口清单

#### 前台公开接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/articles` | 文章列表（仅已发布） |
| GET | `/api/v1/articles/{slug}` | 文章详情，阅读次数 +1 |
| GET | `/api/v1/categories` | 分类列表 |
| GET | `/api/v1/categories/{slug}` | 分类详情 + 该分类下文章 |
| GET | `/api/v1/tags` | 标签列表 |
| GET | `/api/v1/tags/{slug}` | 标签详情 + 该标签下文章 |
| GET | `/api/v1/archives` | 按年月归档已发布文章 |

#### 后台管理接口

> 后台接口受 `ADMIN_ALLOWED_NETWORKS` 保护，生产环境还必须通过 Nginx/Tailscale 限制访问。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/v1/admin/articles` | 文章列表（含草稿），支持状态/分类/标签/关键词筛选 |
| GET | `/api/v1/admin/articles/{id}` | 文章详情（含 Markdown 正文，编辑页面使用） |
| POST | `/api/v1/admin/articles` | 新增文章 |
| PUT | `/api/v1/admin/articles/{id}` | 修改文章 |
| DELETE | `/api/v1/admin/articles/{id}` | 删除文章 |
| PATCH | `/api/v1/admin/articles/{id}/status` | 修改发布状态 |
| GET | `/api/v1/admin/categories` | 分类列表 |
| POST | `/api/v1/admin/categories` | 新增分类 |
| PUT | `/api/v1/admin/categories/{id}` | 修改分类 |
| DELETE | `/api/v1/admin/categories/{id}` | 删除分类（文章保留，分类置空） |
| GET | `/api/v1/admin/tags` | 标签列表 |
| POST | `/api/v1/admin/tags` | 新增标签 |
| PUT | `/api/v1/admin/tags/{id}` | 修改标签 |
| DELETE | `/api/v1/admin/tags/{id}` | 删除标签（文章保留，仅删除关联） |
| POST | `/api/v1/admin/upload` | 上传图片 |

> `GET /api/v1/admin/articles/{id}` 是对大纲的补充：后台列表不返回正文，编辑文章需要该接口读取 Markdown 内容。

#### 请求示例

新增文章：

```json
POST /api/v1/admin/articles
{
  "title": "FastAPI 入门",
  "slug": "fastapi-intro",
  "summary": "一篇文章了解 FastAPI",
  "content": "# 标题\n\n![图片](/uploads/articles/xxx.png)",
  "cover": "/uploads/covers/xxx.webp",
  "category_id": 1,
  "tag_ids": [1, 2],
  "status": 1
}
```

`slug` 规则：只能包含小写字母、数字和连字符，例如 `fastapi-intro`。slug 全局唯一，重复返回 409。

发布状态：

- `status = 0`：草稿，前台不可见
- `status = 1`：已发布，前台可见，首次发布时自动写入 `published_at`
- 取消发布不会清空历史发布时间；重新发布不会覆盖第一次发布时间

### 分页与筛选

列表接口统一使用：

| 参数 | 说明 |
| --- | --- |
| `page` | 页码，从 1 开始，默认 1 |
| `page_size` | 每页数量，前台最大 50，后台最大 100，默认 10 |
| `keyword` | 标题关键词 |
| `category` | 前台：分类 slug |
| `tag` | 前台：标签 slug |
| `category_id` | 后台：分类 ID |
| `tag_id` | 后台：标签 ID |
| `status` | 后台：0 草稿 / 1 已发布 |

分页响应：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [],
    "total": 100,
    "page": 1,
    "page_size": 10,
    "pages": 10
  }
}
```

> 所有时间以 UTC 存储和返回，前端展示时自行转换为本地时区。

---

## 三、图片上传与访问

### 1. 上传

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/admin/upload" \
  -F "file=@cover.png" \
  -F "purpose=cover"
```

- `purpose=cover`：保存到 `uploads/covers/`，用于文章封面
- `purpose=article`：保存到 `uploads/articles/`，用于 Markdown 正文

响应：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "url": "/uploads/covers/5f2c9d0e8b6a4c3f9e1d7a2b4c6d8e0f.webp",
    "filename": "5f2c9d0e8b6a4c3f9e1d7a2b4c6d8e0f.webp",
    "size": 12345,
    "content_type": "image/webp"
  }
}
```

安全措施：

- 仅允许 jpg / jpeg / png / webp
- 通过文件头（魔数）校验真实类型，并检查内容与扩展名一致
- 默认最大 5MB，可通过 `MAX_UPLOAD_SIZE_MB` 调整
- 使用 UUID 随机文件名，完全不使用用户文件名，避免路径穿越和重名覆盖
- 图片地址写入数据库（`blog_article.cover` 或 Markdown 正文），MySQL 不保存二进制数据

在 Markdown 中引用：

```markdown
![架构图](/uploads/articles/5f2c9d0e8b6a4c3f9e1d7a2b4c6d8e0f.png)
```

### 2. 本地访问

`SERVE_UPLOADS=true`（默认）时，FastAPI 会把 `/uploads` 挂载为静态目录，本地直接访问：

```text
http://127.0.0.1:8000/uploads/articles/xxx.png
```

### 3. 生产访问

生产环境建议由 Nginx 直接提供图片，FastAPI 不处理图片请求：

```nginx
location /uploads/ {
    alias /opt/personal-blog/backend/uploads/;
    expires 30d;
    add_header Cache-Control "public";
    try_files $uri =404;
}
```

此时可把 `.env` 中的 `SERVE_UPLOADS` 设为 `false`。

### 4. 图片管理约定

- 修改文章时**不自动删除旧图片**
- 删除文章时**不自动删除图片文件**，避免误删仍被 Markdown 引用的图片
- 图片目录必须持久化，代码更新不能删除已有图片
- Windows 与 Linux 通过 `UPLOAD_DIR` 配置不同路径；相对路径统一相对于 `backend/` 目录

---

## 四、运行测试

测试使用 SQLite（aiosqlite）和临时图片目录，**不需要启动 MySQL**，也不会影响本地数据。

```powershell
pip install -r requirements-dev.txt
pytest -q
```

覆盖内容：

- 文章 CRUD、发布/取消发布、slug 冲突、分页和筛选、阅读量
- 分类/标签 CRUD、冲突处理、详情文章、删除后的关联处理
- 年月归档
- 图片上传：格式、真实类型、大小、路径穿越、静态访问
- 后台接口 IP 白名单
- ORM 结构（四张表、LONGTEXT、联合唯一、外键级联）

---

## 五、Linux ECS 部署

目标环境：Alibaba Cloud Linux 3、2 核 2GB、已安装 Podman、已有 Nginx 占用 80 端口、已配置 Tailscale。

> **重要**：下面涉及的 Nginx 配置只是需要合并到已有 server 块的片段，不要覆盖现有网站配置。

### 1. 准备目录和代码

```bash
sudo mkdir -p /opt/personal-blog
sudo chown -R $USER:$USER /opt/personal-blog

# 把项目上传/克隆到 /opt/personal-blog/backend
cd /opt/personal-blog/backend

cp .env.example .env
vim .env
```

服务器 `.env` 示例：

```dotenv
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=blog
MYSQL_PASSWORD=你的数据库密码
MYSQL_DATABASE=personal_blog

UPLOAD_DIR=/opt/personal-blog/backend/uploads
IMAGE_BASE_URL=/uploads
MAX_UPLOAD_SIZE_MB=5
SERVE_UPLOADS=false

# 只允许 Tailscale 网段（按实际网段调整）
ADMIN_ALLOWED_NETWORKS=100.64.0.0/10,127.0.0.1/32
TRUST_PROXY_HEADERS=true
```

MySQL 安全：

- MySQL 只监听 `127.0.0.1` 或内网地址，**不要暴露公网**
- 使用专用账号并限制权限
- 数据库创建参考 `scripts/create_database.sql`

### 2. 部署脚本

```bash
cd /opt/personal-blog/backend
bash deploy.sh
```

脚本会：

- 检查 Python 3.11+
- 创建 `.venv` 并安装 `requirements.txt`
- 检查 `.env`（缺失时复制示例并退出，不会覆盖已存在文件）
- 创建 `uploads/covers`、`uploads/articles`
- 提示数据库初始化
- 若已配置 systemd 服务则重启

然后初始化数据库表：

```bash
.venv/bin/python scripts/init_db.py
# 可选：写入示例分类/标签/文章（幂等，不会覆盖已有文章）
.venv/bin/python scripts/init_data.py
```

脚本**不会**删除数据库、图片目录或已有数据。

### 3. systemd 服务

```bash
sudo cp deploy/blog-backend.service /etc/systemd/system/
sudo vim /etc/systemd/system/blog-backend.service   # 修改 User / 路径
sudo systemctl daemon-reload
sudo systemctl enable --now blog-backend
sudo systemctl status blog-backend
```

服务只监听 `127.0.0.1:8000`，并且只启动 **1 个 worker**（适配 2GB 内存）。

常用命令：

```bash
sudo systemctl restart blog-backend
sudo journalctl -u blog-backend -f
```

### 4. Nginx 反向代理

参考 `deploy/nginx-blog.conf.example`，把需要的 `location` 合并到**现有** server 块中：

- `/api/v1/admin/`：只允许 Tailscale 网段和本机
- `/api/v1/`：反向代理到 FastAPI
- `/uploads/`：alias 到真实图片目录

修改后先检查再重载：

```bash
sudo nginx -t
sudo systemctl reload nginx
```

不要执行 `nginx -s stop` 或覆盖现有站点配置。

### 5. 后台接口安全（Tailscale）

本项目**没有登录认证**，因此后台管理接口绝不能直接暴露公网。推荐：

1. **Nginx 层**：`allow 100.64.0.0/10; deny all;`（见示例配置）
2. **应用层**：`ADMIN_ALLOWED_NETWORKS=100.64.0.0/10,127.0.0.1/32`
3. 只有确认部署在 Nginx 后面才设置 `TRUST_PROXY_HEADERS=true`
4. 管理时通过 Tailscale IP 访问，例如 `http://100.x.x.x/api/v1/admin/articles`
5. 云服务器安全组不要开放 8000 端口，只允许 80/443
6. 可选：Swagger 文档 `/docs` 也只允许 Tailscale 访问

前台接口与后台接口已经通过路由前缀清晰区分：`/api/v1/*` 与 `/api/v1/admin/*`。

### 6. Podman 部署（可选）

如果更希望用容器运行，可使用 `deploy/Containerfile`：

```bash
cd /opt/personal-blog/backend

podman build -t personal-blog-backend -f deploy/Containerfile .

podman run -d --name blog-backend --restart=always \
  -p 127.0.0.1:8000:8000 \
  --env-file .env \
  -e UPLOAD_DIR=/app/uploads \
  -v /opt/personal-blog/uploads:/app/uploads \
  personal-blog-backend

# 初始化数据表
podman exec blog-backend python scripts/init_db.py
```

注意：

- 图片目录必须用 volume 挂载到宿主机，否则容器重建后图片会丢失
- Nginx 的 `/uploads/` alias 指向宿主机的 `/opt/personal-blog/uploads/`
- 宿主机只映射 `127.0.0.1:8000`，由 Nginx 反向代理

---

## 六、数据备份与恢复

### 图片备份

```bash
cd /opt/personal-blog/backend
tar -czf uploads-$(date +%F).tar.gz uploads
```

恢复前先停止服务，解压时**不要删除已有图片**：

```bash
sudo systemctl stop blog-backend
# 先备份当前目录
tar -czf uploads-before-restore-$(date +%F).tar.gz uploads
# 解压恢复到原位置（覆盖同名文件）
tar -xzf uploads-2026-01-01.tar.gz -C /opt/personal-blog/backend
sudo systemctl start blog-backend
```

图片目录应纳入日常备份（对象存储、rsync 或云盘快照均可）。

### 数据库备份

```bash
mysqldump -u blog -p --single-transaction --routines --triggers \
  personal_blog > personal_blog-$(date +%F).sql
```

恢复：

```bash
mysql -u blog -p personal_blog < personal_blog-2026-01-01.sql
```

> 恢复数据库不会恢复图片文件；数据库和 uploads 目录应一起备份。

---

## 七、数据库结构升级（Alembic，可选）

第一版使用 `create_all` 建表，不强制引入 Alembic。后续表结构需要升级时可以：

```bash
pip install alembic
alembic init alembic
```

在 `alembic/env.py` 中：

- 导入 `app.database.base.Base` 和 `app.models`
- 设置 `target_metadata = Base.metadata`
- 把同步连接改为使用 `settings.sqlalchemy_database_url` 对应的异步引擎

然后：

```bash
alembic revision --autogenerate -m "init"
alembic upgrade head
```

> 已经用 `init_db.py` 建好的数据库，首次使用 Alembic 时可用 `alembic stamp head` 标记基线。

---

## 八、常见问题

**Q：启动报错 `Unknown database 'personal_blog'`**

先创建数据库（第一步），再执行 `python scripts/init_db.py`（第二步）。两者不能合并。

**Q：启动报错 `Access denied for user`**

检查 `.env` 中的 `MYSQL_USER` / `MYSQL_PASSWORD`，以及 MySQL 用户权限。密码含特殊字符时会自动 URL 编码，无需手动处理。

**Q：图片上传返回 400 / 413**

- 400：扩展名不在 jpg/jpeg/png/webp 内，或文件头与扩展名不一致
- 413：超过 `MAX_UPLOAD_SIZE_MB`
- Nginx 作为代理时，还需要设置 `client_max_body_size`（示例为 6m）

**Q：上传成功但访问图片 404**

- 本地：确认 `SERVE_UPLOADS=true`
- 生产：确认 Nginx `location /uploads/` 的 `alias` 指向真实目录，并且以 `/` 结尾
- 确认 `IMAGE_BASE_URL` 与 Nginx 暴露的路径一致

**Q：前台列表看不到文章**

前台只返回 `status = 1` 的文章。新增文章默认是草稿，需要通过 `PATCH /api/v1/admin/articles/{id}/status` 发布。

**Q：修改 `UPLOAD_DIR` 后图片找不到**

`UPLOAD_DIR` 的相对路径以 `backend/` 为基准。服务器建议使用绝对路径，例如 `/opt/personal-blog/backend/uploads`。修改目录后需要把旧图片迁移到新目录。

**Q：时间显示相差 8 小时**

数据库统一存 UTC。前端展示时转换为本地时区即可。

**Q：如何限制后台接口访问**

本地开发可留空 `ADMIN_ALLOWED_NETWORKS`；生产环境必须同时配置 Nginx allow/deny 和应用层白名单，并通过 Tailscale 访问。
