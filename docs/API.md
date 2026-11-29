# 个人技术博客后端 API 文档

- 应用版本：`1.0.0`
- 基础路径：`/api/v1`
- 数据格式：`application/json`，UTF-8
- 在线文档：`/docs`（Swagger UI）、`/redoc`、`/openapi.json`

本文档与当前代码实现保持一致。启动服务后，也可以直接通过 Swagger UI 调试接口。

---

## 目录

1. [通用说明](#1-通用说明)
2. [接口总览](#2-接口总览)
3. [系统接口](#3-系统接口)
4. [前台公开接口](#4-前台公开接口)
5. [后台管理接口](#5-后台管理接口)
6. [数据模型](#6-数据模型)
7. [错误码与错误示例](#7-错误码与错误示例)
8. [调用示例](#8-调用示例)

---

## 1. 通用说明

### 1.1 基础地址

| 环境 | 地址 |
| --- | --- |
| 本地开发 | `http://127.0.0.1:8000/api/v1` |
| 服务器（Nginx 反向代理） | `http://你的域名/api/v1` |

健康检查：`GET /api/v1/health`。

### 1.2 统一响应格式

所有接口（包括错误响应）都返回以下结构：

```json
{
  "code": 0,
  "message": "success",
  "data": {}
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `code` | int | 业务码，`0` 表示成功，非 `0` 表示失败 |
| `message` | string | 提示信息，成功时为 `success`，失败时为具体原因 |
| `data` | any / null | 业务数据，失败时为 `null` |

HTTP 状态码同时保持语义正确：创建成功返回 `201`，资源不存在返回 `404`，冲突返回 `409`，参数校验失败返回 `422`。

### 1.3 分页结构

列表分页接口的 `data` 为：

```json
{
  "items": [],
  "total": 0,
  "page": 1,
  "page_size": 10,
  "pages": 0
}
```

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `items` | array | 当前页数据 |
| `total` | int | 总条数 |
| `page` | int | 当前页码 |
| `page_size` | int | 每页数量 |
| `pages` | int | 总页数，`total` 为 0 时为 0 |

`page` 从 `1` 开始；页码超过总页数时返回空数组。

### 1.4 时间与 slug

- 所有时间字段格式为 ISO 8601，例如 `2026-11-08T08:45:00`。
- 数据库统一存储 **UTC 的 naive datetime**（不带时区），前端如需展示北京时间请自行加 8 小时。
- `slug` 规则：`^[a-z0-9]+(?:-[a-z0-9]+)*$`，即只能使用小写字母、数字和连字符，例如 `fastapi-async-sqlalchemy`。

### 1.5 访问控制

- `/api/v1/admin/**` 为后台管理接口，**第一版没有登录认证**，绝不能直接暴露到公网。
- 应用层通过环境变量 `ADMIN_ALLOWED_NETWORKS` 限制来源 IP/CIDR，逗号分隔：
  - 留空：不限制，仅适合本地开发；
  - 配置了但全部无法解析：拒绝所有访问（fail closed）；
  - 生产建议：`100.64.0.0/10,127.0.0.1/32`（Tailscale 网段 + 本机）。
- 只有在 Nginx 等可信反向代理之后才设置 `TRUST_PROXY_HEADERS=true`，否则客户端可以伪造 `X-Forwarded-For`。Nginx 示例已将其覆盖为真实来源地址。
- 被拒绝时返回：

```json
{
  "code": 40301,
  "message": "管理接口仅允许内网访问，请通过 Tailscale 访问",
  "data": null
}
```

### 1.6 排序规则

- 文章列表：`published_at` 倒序，相同时间按 `id` 倒序；草稿没有发布时间，排在已发布文章之后。
- 分类列表：`sort` 升序，再按 `id` 升序。
- 标签列表：`id` 升序。
- 归档：按年月倒序。

---

## 2. 接口总览

| 方法 | 路径 | 说明 | 访问 |
| --- | --- | --- | --- |
| GET | `/health` | 健康检查 | 公开 |
| GET | `/articles` | 文章列表（仅已发布） | 公开 |
| GET | `/articles/{slug}` | 文章详情（累计阅读量） | 公开 |
| GET | `/categories` | 分类列表 | 公开 |
| GET | `/categories/{slug}` | 分类详情及其文章 | 公开 |
| GET | `/tags` | 标签列表 | 公开 |
| GET | `/tags/{slug}` | 标签详情及其文章 | 公开 |
| GET | `/archives` | 按年月归档已发布文章 | 公开 |
| GET | `/admin/articles` | 后台文章列表（含草稿） | 后台 |
| GET | `/admin/articles/{article_id}` | 后台文章详情 | 后台 |
| POST | `/admin/articles` | 新增文章 | 后台 |
| PUT | `/admin/articles/{article_id}` | 修改文章 | 后台 |
| PATCH | `/admin/articles/{article_id}/status` | 修改发布状态 | 后台 |
| DELETE | `/admin/articles/{article_id}` | 删除文章 | 后台 |
| GET | `/admin/categories` | 后台分类列表 | 后台 |
| POST | `/admin/categories` | 新增分类 | 后台 |
| PUT | `/admin/categories/{category_id}` | 修改分类 | 后台 |
| DELETE | `/admin/categories/{category_id}` | 删除分类 | 后台 |
| GET | `/admin/tags` | 后台标签列表 | 后台 |
| POST | `/admin/tags` | 新增标签 | 后台 |
| PUT | `/admin/tags/{tag_id}` | 修改标签 | 后台 |
| DELETE | `/admin/tags/{tag_id}` | 删除标签 | 后台 |
| POST | `/admin/upload` | 上传图片 | 后台 |

> 所有路径均需加前缀 `/api/v1`。

---

## 3. 系统接口

### 3.1 健康检查

`GET /api/v1/health`

无需参数。用于检查应用进程是否正常（不检查数据库）。

响应 `200`：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "status": "ok",
    "version": "1.0.0"
  }
}
```

---

## 4. 前台公开接口

### 4.1 文章列表

`GET /api/v1/articles`

只返回 `status = 1` 的已发布文章，不返回 Markdown 正文。

**查询参数**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `page` | int | 否 | `1` | 页码，最小 1 |
| `page_size` | int | 否 | `10` | 每页数量，范围 1–50 |
| `category` | string | 否 | - | 分类 **slug** |
| `tag` | string | 否 | - | 标签 **slug** |
| `keyword` | string | 否 | - | 标题关键词，最长 100，`%`、`_` 会被转义 |

说明：

- `category` 或 `tag` 不存在时返回 `404`。
- `keyword` 只匹配标题，不搜索正文。
- 多个筛选条件同时传入时取交集。

**请求示例**

```bash
curl "http://127.0.0.1:8000/api/v1/articles?page=1&page_size=10&category=backend&tag=fastapi&keyword=异步"
```

**响应 `200`**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "items": [
      {
        "id": 1,
        "title": "FastAPI + SQLAlchemy 2.0 异步开发实践",
        "slug": "fastapi-async-sqlalchemy",
        "summary": "从引擎配置、Session 管理到常见坑，记录这个博客后端采用异步技术栈的实践经验。",
        "cover": "/uploads/covers/fastapi-async-sqlalchemy.webp",
        "status": 1,
        "view_count": 12,
        "published_at": "2026-08-16T09:00:00",
        "created_at": "2026-08-15T21:30:00",
        "updated_at": "2026-08-16T09:00:00",
        "category": {
          "id": 1,
          "name": "后端开发",
          "slug": "backend"
        },
        "tags": [
          { "id": 1, "name": "Python", "slug": "python" },
          { "id": 2, "name": "FastAPI", "slug": "fastapi" },
          { "id": 3, "name": "MySQL", "slug": "mysql" }
        ]
      }
    ],
    "total": 4,
    "page": 1,
    "page_size": 10,
    "pages": 1
  }
}
```

### 4.2 文章详情

`GET /api/v1/articles/{slug}`

只允许查询已发布文章；草稿与不存在的文章都返回 `404`。

**路径参数**

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `slug` | string | 文章唯一标识，1–200 字符 |

**重要行为**：每调用一次该接口，文章的 `view_count` 会原子自增 1。后台预览请使用 `/admin/articles/{article_id}`，不会增加阅读量。

**响应 `200`**

在文章列表项的基础上增加 `content` 字段：

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "title": "FastAPI + SQLAlchemy 2.0 异步开发实践",
    "slug": "fastapi-async-sqlalchemy",
    "summary": "从引擎配置、Session 管理到常见坑，记录这个博客后端采用异步技术栈的实践经验。",
    "content": "# FastAPI + SQLAlchemy 2.0 异步开发实践\n\n这个博客的后端……",
    "cover": "/uploads/covers/fastapi-async-sqlalchemy.webp",
    "status": 1,
    "view_count": 13,
    "published_at": "2026-08-16T09:00:00",
    "created_at": "2026-08-15T21:30:00",
    "updated_at": "2026-08-16T09:00:00",
    "category": { "id": 1, "name": "后端开发", "slug": "backend" },
    "tags": [
      { "id": 1, "name": "Python", "slug": "python" },
      { "id": 2, "name": "FastAPI", "slug": "fastapi" },
      { "id": 3, "name": "MySQL", "slug": "mysql" }
    ]
  }
}
```

### 4.3 分类列表

`GET /api/v1/categories`

无参数。按 `sort` 升序、`id` 升序返回全部分类。

**响应 `200`**

```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "id": 1,
      "name": "后端开发",
      "slug": "backend",
      "description": "Python、FastAPI、数据库与服务器端实践",
      "sort": 10,
      "created_at": "2026-11-01T10:00:00",
      "updated_at": "2026-11-01T10:00:00"
    }
  ]
}
```

### 4.4 分类详情及文章

`GET /api/v1/categories/{slug}`

返回分类信息，以及该分类下 **已发布** 文章的分页列表。

**路径参数**

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `slug` | string | 分类 slug，1–50 字符 |

**查询参数**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `page` | int | 否 | `1` | 页码，最小 1 |
| `page_size` | int | 否 | `10` | 每页数量，范围 1–50 |

**响应 `200`**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "name": "后端开发",
    "slug": "backend",
    "description": "Python、FastAPI、数据库与服务器端实践",
    "sort": 10,
    "created_at": "2026-11-01T10:00:00",
    "updated_at": "2026-11-01T10:00:00",
    "articles": {
      "items": [],
      "total": 3,
      "page": 1,
      "page_size": 10,
      "pages": 1
    }
  }
}
```

### 4.5 标签列表

`GET /api/v1/tags`

无参数。按 `id` 升序返回全部标签。

**响应 `200`**

```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "id": 1,
      "name": "Python",
      "slug": "python",
      "created_at": "2026-11-01T10:00:00"
    }
  ]
}
```

### 4.6 标签详情及文章

`GET /api/v1/tags/{slug}`

返回标签信息，以及该标签下 **已发布** 文章的分页列表。

**路径参数**

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `slug` | string | 标签 slug，1–50 字符 |

**查询参数**：同分类详情（`page`、`page_size`，`page_size` 最大 50）。

**响应 `200`**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 1,
    "name": "Python",
    "slug": "python",
    "created_at": "2026-11-01T10:00:00",
    "articles": {
      "items": [],
      "total": 2,
      "page": 1,
      "page_size": 10,
      "pages": 1
    }
  }
}
```

### 4.7 文章归档

`GET /api/v1/archives`

无参数。返回所有已发布且有发布时间的文章，按年月分组、年月倒序。每组中的文章按发布时间倒序，包含文章列表项（不含正文）。

**响应 `200`**

```json
{
  "code": 0,
  "message": "success",
  "data": [
    {
      "year": 2026,
      "month": 11,
      "count": 1,
      "articles": [
        {
          "id": 4,
          "title": "Linux 服务器部署检查清单",
          "slug": "linux-server-deploy-checklist",
          "summary": "从端口、systemd、Nginx 到图片持久化，整理一份可逐项核对的部署清单。",
          "cover": "/uploads/covers/linux-server-deploy-checklist.webp",
          "status": 1,
          "view_count": 8,
          "published_at": "2026-11-08T08:45:00",
          "created_at": "2026-11-07T21:00:00",
          "updated_at": "2026-11-08T08:45:00",
          "category": { "id": 1, "name": "后端开发", "slug": "backend" },
          "tags": [
            { "id": 5, "name": "Linux", "slug": "linux" },
            { "id": 6, "name": "Docker", "slug": "docker" },
            { "id": 3, "name": "MySQL", "slug": "mysql" }
          ]
        }
      ]
    }
  ]
}
```

---

## 5. 后台管理接口

> 以下接口全部受 `ADMIN_ALLOWED_NETWORKS` 保护。没有通过白名单校验时返回 `403` / `40301`。

### 5.1 后台文章列表

`GET /api/v1/admin/articles`

与前台列表的区别：包含草稿，支持按状态筛选，`page_size` 最大 100。

**查询参数**

| 参数 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `page` | int | 否 | `1` | 页码，最小 1 |
| `page_size` | int | 否 | `10` | 每页数量，范围 1–100 |
| `status` | int | 否 | - | `0` 草稿，`1` 已发布；不传则全部 |
| `category_id` | int | 否 | - | 分类 ID，最小 1 |
| `tag_id` | int | 否 | - | 标签 ID，最小 1 |
| `keyword` | string | 否 | - | 标题关键词，最长 100 |

响应结构与前台文章列表一致（`Page[ArticleListItem]`，不含正文）。

### 5.2 后台文章详情

`GET /api/v1/admin/articles/{article_id}`

**路径参数**

| 参数 | 类型 | 说明 |
| --- | --- | --- |
| `article_id` | int | 文章 ID，最小 1 |

返回完整文章（含 Markdown 正文），草稿也可以查看，**不会增加阅读量**。

响应结构同 `4.2` 的 `ArticleDetail`。

### 5.3 新增文章

`POST /api/v1/admin/articles`

**请求体**

| 字段 | 类型 | 必填 | 约束 | 说明 |
| --- | --- | --- | --- | --- |
| `title` | string | 是 | 1–200 字符 | 标题 |
| `slug` | string | 是 | 1–200，符合 slug 规则 | 唯一标识 |
| `summary` | string / null | 否 | 最长 500 | 摘要 |
| `content` | string | 是 | 至少 1 字符 | Markdown 正文 |
| `cover` | string / null | 否 | 最长 500 | 封面路径或完整 URL |
| `category_id` | int / null | 否 | 分类必须存在 | 分类 ID |
| `tag_ids` | int[] | 否 | 标签必须存在 | 标签 ID 列表，自动去重 |
| `status` | int | 否 | `0` 或 `1`，默认 `0` | `0` 草稿，`1` 已发布 |

行为说明：

- `status = 1` 且未提供发布时间时，服务端自动写入当前 UTC 时间作为 `published_at`。
- `tag_ids` 会去重并保持传入顺序。
- `slug` 重复返回 `409`。
- `category_id` 不存在返回 `404`。
- 任意 `tag_ids` 不存在返回 `400`，消息中包含缺失的 ID 列表。

**请求示例**

```json
{
  "title": "我的第一篇博客",
  "slug": "my-first-post",
  "summary": "这是一篇示例文章",
  "content": "# 我的第一篇博客\n\n正文内容，支持 Markdown，也可以包含代码块。",
  "cover": "/uploads/covers/example.webp",
  "category_id": 1,
  "tag_ids": [1, 2],
  "status": 1
}
```

**响应 `201`**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 6,
    "title": "我的第一篇博客",
    "slug": "my-first-post",
    "summary": "这是一篇示例文章",
    "content": "# 我的第一篇博客\n\n正文内容，支持 Markdown。",
    "cover": "/uploads/covers/example.webp",
    "status": 1,
    "view_count": 0,
    "published_at": "2026-11-27T08:00:00",
    "created_at": "2026-11-27T08:00:00",
    "updated_at": "2026-11-27T08:00:00",
    "category": { "id": 1, "name": "后端开发", "slug": "backend" },
    "tags": [
      { "id": 1, "name": "Python", "slug": "python" },
      { "id": 2, "name": "FastAPI", "slug": "fastapi" }
    ]
  }
}
```

### 5.4 修改文章

`PUT /api/v1/admin/articles/{article_id}`

局部更新：**只修改请求体中出现的字段**，未出现的字段保持原值。

**路径参数**：`article_id`，int，最小 1。

**请求体**（所有字段均可选，约束与新增相同）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `title` | string | 不能显式传 `null` |
| `slug` | string | 不能显式传 `null`，重复返回 `409` |
| `summary` | string / null | 传 `null` 清空摘要 |
| `content` | string | 不能显式传 `null` |
| `cover` | string / null | 传 `null` 清空封面 |
| `category_id` | int / null | 传 `null` 清空分类；传 ID 则分类必须存在 |
| `tag_ids` | int[] / null | 传 `[]` 清空标签；传 ID 列表则全部必须存在；不传则不修改 |
| `status` | int / null | 不能显式传 `null`；`1` 表示发布 |

行为说明：

- 发布时若 `published_at` 为空，自动补当前 UTC 时间。
- 取消发布（`status = 0`）**不会清空**历史 `published_at`。
- 显式把 `title`、`slug`、`content`、`status` 传为 `null` 返回 `400`。

**请求示例**

```json
{
  "title": "修改后的标题",
  "tag_ids": [],
  "category_id": null
}
```

响应 `200`，返回修改后的完整文章（结构同 `5.3`）。

### 5.5 修改发布状态

`PATCH /api/v1/admin/articles/{article_id}/status`

**请求体**

```json
{ "status": 1 }
```

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `status` | int | 是 | `0` 草稿，`1` 已发布 |

发布时如果从未发布过，自动设置 `published_at`；取消发布不清空发布时间。

响应 `200`，返回完整文章。

### 5.6 删除文章

`DELETE /api/v1/admin/articles/{article_id}`

删除文章，同时删除文章与标签的关联记录（数据库外键 `ON DELETE CASCADE` 兜底）。

**响应 `200`**

```json
{
  "code": 0,
  "message": "删除成功",
  "data": { "id": 6 }
}
```

文章不存在返回 `404`。

### 5.7 后台分类列表

`GET /api/v1/admin/categories`

无参数，响应与前台分类列表一致。

### 5.8 新增分类

`POST /api/v1/admin/categories`

**请求体**

| 字段 | 类型 | 必填 | 约束 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | string | 是 | 1–50 字符，全局唯一 | 分类名称 |
| `slug` | string | 是 | 1–50，符合 slug 规则，全局唯一 | 分类标识 |
| `description` | string / null | 否 | 最长 255 | 分类描述 |
| `sort` | int | 否 | 默认 `0` | 排序值，越小越靠前 |

名称或 slug 重复返回 `409`。

**请求示例**

```json
{
  "name": "数据库",
  "slug": "database",
  "description": "MySQL、Redis 与存储相关文章",
  "sort": 15
}
```

**响应 `201`**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 4,
    "name": "数据库",
    "slug": "database",
    "description": "MySQL、Redis 与存储相关文章",
    "sort": 15,
    "created_at": "2026-11-27T08:00:00",
    "updated_at": "2026-11-27T08:00:00"
  }
}
```

### 5.9 修改分类

`PUT /api/v1/admin/categories/{category_id}`

局部更新，所有字段可选，约束同新增。

- `name`、`slug`、`sort` 不能显式传 `null`；
- `description` 传 `null` 表示清空描述；
- 名称或 slug 与其他分类重复返回 `409`。

响应 `200`，返回修改后的分类。

### 5.10 删除分类

`DELETE /api/v1/admin/categories/{category_id}`

删除分类，**分类下的文章保留**，其 `category_id` 被置为 `NULL`。

**响应 `200`**

```json
{
  "code": 0,
  "message": "删除成功",
  "data": { "id": 4 }
}
```

分类不存在返回 `404`。

### 5.11 后台标签列表

`GET /api/v1/admin/tags`

无参数，响应与前台标签列表一致。

### 5.12 新增标签

`POST /api/v1/admin/tags`

**请求体**

| 字段 | 类型 | 必填 | 约束 | 说明 |
| --- | --- | --- | --- | --- |
| `name` | string | 是 | 1–30 字符，全局唯一 | 标签名称 |
| `slug` | string | 是 | 1–50，符合 slug 规则，全局唯一 | 标签标识 |

名称或 slug 重复返回 `409`。

**请求示例**

```json
{ "name": "Redis", "slug": "redis" }
```

**响应 `201`**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "id": 7,
    "name": "Redis",
    "slug": "redis",
    "created_at": "2026-11-27T08:00:00"
  }
}
```

### 5.13 修改标签

`PUT /api/v1/admin/tags/{tag_id}`

局部更新：

- `name`、`slug` 均可选，但不能显式传 `null`；
- 与其他标签重复返回 `409`。

响应 `200`，返回修改后的标签。

### 5.14 删除标签

`DELETE /api/v1/admin/tags/{tag_id}`

删除标签并清理文章标签关联，**文章本身保留**。

**响应 `200`**

```json
{
  "code": 0,
  "message": "删除成功",
  "data": { "id": 7 }
}
```

标签不存在返回 `404`。

### 5.15 上传图片

`POST /api/v1/admin/upload`

`Content-Type: multipart/form-data`

**表单字段**

| 字段 | 类型 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- | --- |
| `file` | file | 是 | - | 图片文件 |
| `purpose` | string | 否 | `article` | `cover` 保存到 `covers/`，`article` 保存到 `articles/` |

校验规则：

- 仅允许扩展名 `.jpg`、`.jpeg`、`.png`、`.webp`；
- 通过文件头（魔数）校验真实类型，且必须与扩展名一致；
- 大小不能超过 `MAX_UPLOAD_SIZE_MB`（默认 5MB）；
- 文件名由服务端生成 UUID，不使用客户端文件名，避免路径穿越和重名覆盖。

**请求示例**

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/admin/upload" \
  -F "file=@cover.png" \
  -F "purpose=cover"
```

**响应 `201`**

```json
{
  "code": 0,
  "message": "success",
  "data": {
    "url": "/uploads/covers/3f2b8c9d4e5f4a6b8c7d9e0f1a2b3c4d.png",
    "filename": "3f2b8c9d4e5f4a6b8c7d9e0f1a2b3c4d.png",
    "size": 102400,
    "content_type": "image/png"
  }
}
```

把返回的 `url` 填入文章 `cover` 字段，或在 Markdown 正文中作为图片地址使用。

**常见错误**

| HTTP | code | message |
| --- | --- | --- |
| 400 | 40002 | 仅支持 jpg、jpeg、png、webp 格式的图片 |
| 400 | 40002 | 上传文件为空 |
| 400 | 40002 | 文件内容不是有效的图片 |
| 400 | 40002 | 文件内容与扩展名不符 |
| 413 | 41301 | 图片大小不能超过 5MB |

---

## 6. 数据模型

### 6.1 ArticleListItem（文章列表项）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | int | 文章 ID |
| `title` | string | 标题 |
| `slug` | string | 唯一标识 |
| `summary` | string / null | 摘要 |
| `cover` | string / null | 封面路径或 URL |
| `status` | int | `0` 草稿，`1` 已发布 |
| `view_count` | int | 阅读次数 |
| `published_at` | datetime / null | 发布时间，草稿可为空 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |
| `category` | object / null | `{id, name, slug}` |
| `tags` | array | `[{id, name, slug}]` |

### 6.2 ArticleDetail（文章详情）

包含 `ArticleListItem` 的所有字段，并额外包含：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `content` | string | Markdown 正文 |

### 6.3 CategoryOut（分类）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | int | 分类 ID |
| `name` | string | 分类名称 |
| `slug` | string | 唯一标识 |
| `description` | string / null | 描述 |
| `sort` | int | 排序值 |
| `created_at` | datetime | 创建时间 |
| `updated_at` | datetime | 更新时间 |

### 6.4 TagOut（标签）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | int | 标签 ID |
| `name` | string | 标签名称 |
| `slug` | string | 唯一标识 |
| `created_at` | datetime | 创建时间 |

### 6.5 UploadOut（上传结果）

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `url` | string | 可访问的图片地址 |
| `filename` | string | 服务端生成的文件名 |
| `size` | int | 文件大小（字节） |
| `content_type` | string | `image/jpeg`、`image/png` 或 `image/webp` |

---

## 7. 错误码与错误示例

### 7.1 错误码

| HTTP | code | 说明 |
| --- | --- | --- |
| 200 / 201 | `0` | 成功 |
| 400 | `40001` | 业务/参数校验失败，例如标签不存在、显式传空值 |
| 400 | `40002` | 图片上传失败（格式、内容、空文件） |
| 403 | `40301` | 后台接口访问被拒绝 |
| 404 | `40401` | 资源不存在或接口不存在 |
| 409 | `40901` | 唯一约束冲突（slug、名称重复） |
| 413 | `41301` | 上传文件超过大小限制 |
| 422 | `40001` | 请求体/查询参数格式校验失败 |
| 500 | `50001` | 服务器内部错误（`DEBUG=true` 时附带异常信息） |

### 7.2 错误示例

参数校验失败（`422`）：

```json
{
  "code": 40001,
  "message": "参数校验失败：slug: String should match pattern '^[a-z0-9]+(?:-[a-z0-9]+)*$'",
  "data": null
}
```

资源不存在（`404`）：

```json
{
  "code": 40401,
  "message": "文章不存在",
  "data": null
}
```

slug 重复（`409`）：

```json
{
  "code": 40901,
  "message": "文章 slug 已存在",
  "data": null
}
```

后台访问被拒绝（`403`）：

```json
{
  "code": 40301,
  "message": "管理接口仅允许内网访问，请通过 Tailscale 访问",
  "data": null
}
```

接口不存在（`404`）：

```json
{
  "code": 40401,
  "message": "接口不存在",
  "data": null
}
```

---

## 8. 调用示例

### 8.1 前台：获取文章列表和详情

```bash
curl -s "http://127.0.0.1:8000/api/v1/articles?page=1&page_size=10"
curl -s "http://127.0.0.1:8000/api/v1/articles/fastapi-async-sqlalchemy"
```

### 8.2 后台：新增文章

```bash
curl -X POST "http://127.0.0.1:8000/api/v1/admin/articles" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "我的第一篇博客",
    "slug": "my-first-post",
    "summary": "示例摘要",
    "content": "# 标题\n\n正文",
    "category_id": 1,
    "tag_ids": [1, 2],
    "status": 1
  }'
```

### 8.3 后台：发布草稿

```bash
curl -X PATCH "http://127.0.0.1:8000/api/v1/admin/articles/5/status" \
  -H "Content-Type: application/json" \
  -d '{"status": 1}'
```

### 8.4 后台：上传封面并创建文章

```bash
# 1. 上传图片，拿到 data.url
curl -X POST "http://127.0.0.1:8000/api/v1/admin/upload" \
  -F "file=@cover.png" \
  -F "purpose=cover"

# 2. 创建文章时把封面路径写入 cover
curl -X POST "http://127.0.0.1:8000/api/v1/admin/articles" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "带封面的文章",
    "slug": "post-with-cover",
    "content": "# 正文",
    "cover": "/uploads/covers/返回的文件名.png",
    "status": 1
  }'
```

### 8.5 通过 SSH 隧道访问 Swagger

```bash
# 在自己电脑上执行
ssh -L 8000:127.0.0.1:8000 用户名@ECS公网IP
```

浏览器打开 `http://127.0.0.1:8000/docs`，可以直接在线调试全部接口。

### 8.6 生产环境注意事项

- 后台接口必须通过 Tailscale 内网访问，Nginx 层限制 `/api/v1/admin/`，应用层同时配置 `ADMIN_ALLOWED_NETWORKS`。
- 不要把 MySQL 的 `3306` 和 Uvicorn 的 `8000` 暴露到公网。
- 生产环境建议由 Nginx 直接提供 `/uploads/` 静态访问，并将 `SERVE_UPLOADS` 设为 `false`。
- 修改 `CORS_ORIGINS` 可允许指定前端域名跨域；留空表示不启用 CORS。
