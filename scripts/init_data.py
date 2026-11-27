"""写入示例分类、标签和文章数据（幂等，重复执行不会产生重复数据）。

使用方法（先执行 init_db.py）：

    python scripts/init_data.py

幂等规则：
- 分类、标签按 slug 或 name 判断，已存在则跳过；
- 文章按 slug 判断，已存在则跳过，**不会覆盖用户修改过的文章内容**；
- 只有新建文章时才建立标签关联，不会重复插入关联表记录。
"""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime
from pathlib import Path

# 保证从任意工作目录执行时都能导入 app 包（也保证能导入同目录的 _common）
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from _common import configure_console_encoding, mask_database_url  # noqa: E402
from sqlalchemy import func, select, text  # noqa: E402

import app.models  # noqa: E402,F401  导入模型以注册到 Base.metadata
from app.core.config import get_settings  # noqa: E402
from app.database.session import AsyncSessionLocal, engine  # noqa: E402
from app.models import BlogArticle, BlogArticleTag, BlogCategory, BlogTag  # noqa: E402

# =============================================================================
# 示例文章正文（真实 Markdown，包含标题、段落、列表和代码块）
# =============================================================================

ARTICLE_FASTAPI = """# FastAPI + SQLAlchemy 2.0 异步开发实践

这个博客的后端基于 FastAPI 和 SQLAlchemy 2.0 的异步接口实现。异步写法在 I/O 密集的 Web 场景里可以用更少的线程支撑更多并发请求，但前提是不要在事件循环里执行阻塞操作。

## 为什么选择异步

- 数据库查询、文件读写和外部 API 调用都可以通过 `await` 让出事件循环。
- FastAPI 原生支持 `async def` 路由，配合 `AsyncSession` 使用时不需要额外适配层。
- 个人博客流量不大，异步的主要收益是资源占用更低，而不是追求极限 QPS。

## 创建异步引擎

连接串通过环境变量拼接，密码不会出现在代码里：

```python
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

engine = create_async_engine(
    "mysql+asyncmy://user:password@127.0.0.1:3306/personal_blog?charset=utf8mb4",
    pool_pre_ping=True,
    pool_recycle=1800,
)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
```

`expire_on_commit=False` 可以避免提交后访问对象属性时再次触发查询，非常适合在接口里直接序列化 ORM 对象。

## 用依赖注入管理 Session

每个请求一个 Session，出现异常时统一回滚：

```python
async def get_db():
    async with SessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
```

业务代码显式调用 `commit()`，这样事务边界清晰，也方便在 service 层处理唯一键冲突。

## 几个容易踩的坑

1. 不要在异步接口里调用同步的 `requests`、`time.sleep` 或阻塞式文件 IO。
2. 关系字段建议使用 `selectin` 预加载，避免序列化时触发懒加载。
3. 批量更新阅读量时使用 SQL 表达式自增，避免“读-改-写”导致丢失更新。
4. 生产环境从 `uvicorn --workers 1` 起步，2 核 2GB 的服务器不需要开太多进程。

## 小结

异步不是目的，稳定、可维护才是。对于个人项目，选择自己看得懂、调得动的方案，比堆叠复杂组件更重要。
"""

ARTICLE_MYSQL_INDEX = """# MySQL 索引优化笔记：从 EXPLAIN 到覆盖索引

慢查询往往不是数据库性能不够，而是索引没有设计好。这篇文章记录我在博客项目中排查查询性能的步骤，以及几个常用的优化手段。

## 第一步：用 EXPLAIN 看清执行计划

博客列表最常见的查询是“已发布文章按发布时间倒序分页”：

```sql
EXPLAIN SELECT id, title, slug, published_at
FROM blog_article
WHERE status = 1
ORDER BY published_at DESC
LIMIT 10;
```

重点观察以下字段：

- `type`：最好达到 `range` 或 `ref`，出现 `ALL` 说明在扫全表。
- `key`：实际使用的索引；为 `NULL` 表示没有走索引。
- `rows`：预估扫描行数，越小越好。
- `Extra`：出现 `Using filesort` 或 `Using temporary` 时要留意。

## 组合索引与最左前缀

针对上面的查询，我为文章表建立了组合索引：

```sql
ALTER TABLE blog_article
  ADD INDEX ix_blog_article_status_published_at (status, published_at);
```

组合索引遵循最左前缀原则。如果查询只按 `published_at` 过滤而不带 `status`，这个索引通常无法被有效利用。设计索引前，先确认真实的查询模式。

## 覆盖索引

如果查询需要的列都在索引里，数据库可以直接从索引返回结果，不必回表：

```sql
SELECT published_at FROM blog_article
WHERE status = 1
ORDER BY published_at DESC;
```

上面的查询只需要 `status` 和 `published_at`，正好被组合索引覆盖。

## 一些建议

1. 不要给每个字段都建索引，写入时维护索引同样有成本。
2. 模糊搜索 `LIKE '%关键词%'` 无法使用普通 B-Tree 索引，数据量大时应考虑全文检索。
3. 定期查看慢查询日志，用真实 SQL 验证优化效果。
4. 修改索引前后都跑一次 `EXPLAIN`，不要凭感觉优化。

索引优化的核心是理解查询，而不是背规则。先找到慢在哪，再决定加什么。
"""

ARTICLE_VUE3 = """# Vue 3 Composition API 实战：把逻辑抽成可复用的组合式函数

页面里的数据请求、分页和加载状态如果全部堆在组件中，很快就会变得难以阅读。Composition API 提供了一种更自然的方式：把相关逻辑收拢到一个组合式函数里，让组件只关心展示。

## 从 Options API 到 Composition API

Options API 按 `data`、`computed`、`methods` 切分代码，同一个业务逻辑经常被拆散在多个选项中。Composition API 则允许我们按“功能”组织代码，相关的状态和方法放在一起。

```ts
import { ref, computed } from "vue";

export function useArticleList(initialPage = 1) {
  const page = ref(initialPage);
  const pageSize = ref(10);
  const total = ref(0);
  const loading = ref(false);
  const articles = ref<Article[]>([]);

  const pages = computed(() => Math.ceil(total.value / pageSize.value));

  async function load() {
    loading.value = true;
    try {
      const response = await fetch(
        `/api/v1/articles?page=${page.value}&page_size=${pageSize.value}`
      );
      const body = await response.json();
      articles.value = body.data.items;
      total.value = body.data.total;
    } finally {
      loading.value = false;
    }
  }

  return { page, pageSize, total, pages, loading, articles, load };
}
```

在组件中使用：

```vue
<script setup lang="ts">
import { onMounted } from "vue";
import { useArticleList } from "@/composables/useArticleList";

const { articles, loading, page, load } = useArticleList();
onMounted(load);
</script>
```

## 组合式函数的命名与边界

- 以 `use` 开头，方便一眼识别。
- 只暴露组件真正需要的状态和方法。
- 内部可以继续组合其他 `useXxx`，但不要隐藏副作用。
- 与 UI 强相关的逻辑留在组件里，数据获取和通用状态放进 composable。

## 状态管理的选择

个人博客这类项目不一定需要引入完整的状态管理库。页面级状态用 `ref` 和 `provide/inject` 就够了；只有当多个页面共享登录态、主题或复杂缓存时，再考虑 Pinia 之类的方案。

先把逻辑拆分清楚，再决定需不需要工具，往往能少写很多代码。
"""

ARTICLE_LINUX_DEPLOY = """# Linux 服务器部署检查清单

把 FastAPI 应用部署到一台 2 核 2GB 的云服务器并不复杂，但容易在细节上翻车。下面是我每次上线前会逐项确认的清单。

## 1. 网络与端口

- 应用只监听 `127.0.0.1:8000`，由 Nginx 反向代理。
- 安全组只开放 80/443，不开放 8000 和 3306。
- MySQL 只允许本机或内网访问。
- 后台管理接口通过 Tailscale 内网访问，Nginx 配置 `allow/deny`。

## 2. 进程管理

使用 systemd 托管，保证异常退出后自动重启：

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now blog-backend
sudo systemctl status blog-backend --no-pager
sudo journalctl -u blog-backend -f
```

只启动一个 worker，避免小内存机器被多个进程拖垮。

## 3. 静态资源与持久化

图片目录必须持久化，不能随代码更新被删除：

```bash
mkdir -p /opt/personal-blog/backend/uploads/{covers,articles}
```

Nginx 直接提供 `/uploads/` 静态访问，应用不需要处理图片请求。备份时数据库和图片目录要一起备份。

## 4. 上线前自检

```bash
curl -fsS http://127.0.0.1:8000/api/v1/health
nginx -t
sudo systemctl is-active blog-backend
```

## 5. 回滚预案

- 保留上一个版本的代码目录或镜像。
- 数据库变更前先做备份。
- 部署脚本不要自动删除数据库、图片目录或已有数据。

部署不是一锤子买卖，能安全回滚比一次成功更重要。
"""

ARTICLE_CLEAN_CODE = """# 《代码整洁之道》读书笔记：命名、函数与注释

最近重读了 Robert C. Martin 的《代码整洁之道》。书里的很多原则并不新鲜，但每次重读都会提醒自己：写出能运行的代码只是及格线，写出让人愿意维护的代码才需要长期练习。

## 命名是最便宜的重构

好的命名应该回答“它是什么”和“它为什么存在”，而不是“它是怎么实现的”。

- `d`、`data`、`temp` 这类名字应该消失。
- 布尔值用 `is_`、`has_`、`can_` 开头。
- 函数名使用动词，类名使用名词。
- 同一个概念只用一个词，不要在 `fetch`、`get`、`query` 之间随意切换。

## 函数应该短小

一个函数只做一件事，并且把这件事做好。判断标准很简单：能否在不使用“并且”的情况下描述它。

改造前：

```python
def process_article(data):
    if not data.get("title"):
        raise ValueError("标题不能为空")
    content = data.get("content", "").strip()
    tag_ids = data.get("tag_ids", [])
    article = save_article(data["title"], content)
    for tag_id in tag_ids:
        save_article_tag(article.id, tag_id)
    send_notification(article.id)
    return article
```

改造后：

```python
def validate_article(data):
    if not data.get("title"):
        raise ValueError("标题不能为空")

def create_article(data):
    validate_article(data)
    article = save_article(data["title"], data.get("content", "").strip())
    attach_tags(article.id, data.get("tag_ids", []))
    return article
```

每个函数都停留在同一个抽象层次，测试也更容易写。

## 注释要解释“为什么”

代码能表达“做了什么”时，不要再写注释重复一遍。真正有价值的注释是：

- 解释不明显的业务规则。
- 记录踩过的坑和外部系统的限制。
- 标注待偿还的技术债。

## 小结

整洁代码不是一次性的整理，而是每天写代码时的取舍。先让命名准确，再把函数拆小，最后只保留必要的注释。
"""

# =============================================================================
# 示例数据定义
# =============================================================================

SAMPLE_CATEGORIES = [
    {
        "name": "后端开发",
        "slug": "backend",
        "description": "Python、FastAPI、数据库与服务器端实践",
        "sort": 10,
    },
    {
        "name": "前端开发",
        "slug": "frontend",
        "description": "Vue 3、TypeScript 与前端工程化",
        "sort": 20,
    },
    {
        "name": "读书笔记",
        "slug": "reading",
        "description": "技术书籍阅读与思考记录",
        "sort": 30,
    },
]

SAMPLE_TAGS = [
    {"name": "Python", "slug": "python"},
    {"name": "FastAPI", "slug": "fastapi"},
    {"name": "MySQL", "slug": "mysql"},
    {"name": "Vue", "slug": "vue"},
    {"name": "Linux", "slug": "linux"},
    {"name": "Docker", "slug": "docker"},
]

SAMPLE_ARTICLES = [
    {
        "title": "FastAPI + SQLAlchemy 2.0 异步开发实践",
        "slug": "fastapi-async-sqlalchemy",
        "summary": "从引擎配置、Session 管理到常见坑，记录这个博客后端采用异步技术栈的实践经验。",
        "content": ARTICLE_FASTAPI,
        "cover": "/uploads/covers/fastapi-async-sqlalchemy.webp",
        "status": 1,
        "published_at": datetime(2026, 8, 16, 9, 0, 0),
        "created_at": datetime(2026, 8, 15, 21, 30, 0),
        "updated_at": datetime(2026, 8, 16, 9, 0, 0),
        "category_slug": "backend",
        "tag_slugs": ["python", "fastapi", "mysql"],
    },
    {
        "title": "MySQL 索引优化笔记：从 EXPLAIN 到覆盖索引",
        "slug": "mysql-index-optimization",
        "summary": "通过 EXPLAIN 分析慢查询，理解组合索引、最左前缀和覆盖索引的实际使用方式。",
        "content": ARTICLE_MYSQL_INDEX,
        "cover": "/uploads/covers/mysql-index-optimization.webp",
        "status": 1,
        "published_at": datetime(2026, 9, 3, 10, 20, 0),
        "created_at": datetime(2026, 9, 2, 22, 10, 0),
        "updated_at": datetime(2026, 9, 3, 10, 20, 0),
        "category_slug": "backend",
        "tag_slugs": ["mysql", "linux"],
    },
    {
        "title": "Vue 3 Composition API 实战：把逻辑抽成可复用的组合式函数",
        "slug": "vue3-composition-api",
        "summary": "用一个文章列表 composable 演示 ref、computed 和组合式函数的组织方式。",
        "content": ARTICLE_VUE3,
        "cover": "/uploads/covers/vue3-composition-api.webp",
        "status": 1,
        "published_at": datetime(2026, 10, 12, 20, 10, 0),
        "created_at": datetime(2026, 10, 11, 19, 40, 0),
        "updated_at": datetime(2026, 10, 12, 20, 10, 0),
        "category_slug": "frontend",
        "tag_slugs": ["vue"],
    },
    {
        "title": "Linux 服务器部署检查清单",
        "slug": "linux-server-deploy-checklist",
        "summary": "从端口、systemd、Nginx 到图片持久化，整理一份可逐项核对的部署清单。",
        "content": ARTICLE_LINUX_DEPLOY,
        "cover": "/uploads/covers/linux-server-deploy-checklist.webp",
        "status": 1,
        "published_at": datetime(2026, 11, 8, 8, 45, 0),
        "created_at": datetime(2026, 11, 7, 21, 0, 0),
        "updated_at": datetime(2026, 11, 8, 8, 45, 0),
        "category_slug": "backend",
        "tag_slugs": ["linux", "docker", "mysql"],
    },
    {
        "title": "《代码整洁之道》读书笔记：命名、函数与注释",
        "slug": "clean-code-reading-notes",
        "summary": "重读《代码整洁之道》后，对命名、函数拆分和注释价值的几点整理。",
        "content": ARTICLE_CLEAN_CODE,
        "cover": "/uploads/covers/clean-code-reading-notes.webp",
        "status": 0,  # 草稿
        "published_at": None,
        "created_at": datetime(2026, 11, 20, 8, 30, 0),
        "updated_at": datetime(2026, 11, 22, 22, 15, 0),
        "category_slug": "reading",
        "tag_slugs": ["python"],
    },
]


async def _count_rows(session, model) -> int:
    result = await session.execute(select(func.count()).select_from(model))
    return result.scalar_one()


async def init_data() -> None:
    settings = get_settings()

    print("=" * 68)
    print("个人技术博客 - 示例数据初始化")
    print(f"连接串：{mask_database_url(settings.sqlalchemy_database_url)}")
    print("=" * 68)

    created_categories = 0
    skipped_categories = 0
    created_tags = 0
    skipped_tags = 0
    created_articles = 0
    skipped_articles = 0
    created_links = 0
    added_article_titles: list[str] = []

    async with AsyncSessionLocal() as session:
        # 先测试连接；表不存在时会在这里或后续查询中抛出异常
        await session.execute(text("SELECT 1"))
        print("数据库连接：成功\n")

        # ---------- 1. 分类 ----------
        category_rows = (await session.execute(select(BlogCategory))).scalars().all()
        category_by_slug = {row.slug: row for row in category_rows}
        category_by_name = {row.name: row for row in category_rows}

        for item in SAMPLE_CATEGORIES:
            existing = category_by_slug.get(item["slug"]) or category_by_name.get(
                item["name"]
            )
            if existing is not None:
                # 兼容“名称相同但 slug 被用户改过”的情况
                category_by_slug.setdefault(item["slug"], existing)
                skipped_categories += 1
                continue

            category = BlogCategory(**item)
            session.add(category)
            category_by_slug[item["slug"]] = category
            category_by_name[item["name"]] = category
            created_categories += 1

        # ---------- 2. 标签 ----------
        tag_rows = (await session.execute(select(BlogTag))).scalars().all()
        tag_by_slug = {row.slug: row for row in tag_rows}
        tag_by_name = {row.name: row for row in tag_rows}

        for item in SAMPLE_TAGS:
            existing = tag_by_slug.get(item["slug"]) or tag_by_name.get(item["name"])
            if existing is not None:
                tag_by_slug.setdefault(item["slug"], existing)
                skipped_tags += 1
                continue

            tag = BlogTag(**item)
            session.add(tag)
            tag_by_slug[item["slug"]] = tag
            tag_by_name[item["name"]] = tag
            created_tags += 1

        # ---------- 3. 文章及标签关联 ----------
        existing_article_slugs = set(
            (await session.execute(select(BlogArticle.slug))).scalars().all()
        )

        for item in SAMPLE_ARTICLES:
            if item["slug"] in existing_article_slugs:
                # 已存在则完全跳过，不更新正文，也不补充标签关联
                skipped_articles += 1
                continue

            category = category_by_slug.get(item["category_slug"])
            if category is None:
                raise RuntimeError(
                    f"文章 {item['slug']} 引用的分类不存在：{item['category_slug']}"
                )

            missing_tags = [
                slug for slug in item["tag_slugs"] if slug not in tag_by_slug
            ]
            if missing_tags:
                raise RuntimeError(
                    f"文章 {item['slug']} 引用的标签不存在：{missing_tags}"
                )
            tags = [tag_by_slug[slug] for slug in item["tag_slugs"]]

            session.add(
                BlogArticle(
                    title=item["title"],
                    slug=item["slug"],
                    summary=item["summary"],
                    content=item["content"],
                    cover=item["cover"],
                    status=item["status"],
                    published_at=item["published_at"],
                    created_at=item["created_at"],
                    updated_at=item["updated_at"],
                    category=category,
                    tags=tags,
                )
            )
            existing_article_slugs.add(item["slug"])
            created_articles += 1
            created_links += len(tags)
            added_article_titles.append(item["title"])

        try:
            await session.commit()
        except Exception:
            await session.rollback()
            raise

        # ---------- 4. 输出结果和当前总数 ----------
        total_categories = await _count_rows(session, BlogCategory)
        total_tags = await _count_rows(session, BlogTag)
        total_articles = await _count_rows(session, BlogArticle)
        total_links = await _count_rows(session, BlogArticleTag)

    print("写入结果：")
    print(f"  分类：新增 {created_categories} 个，跳过已存在 {skipped_categories} 个")
    print(f"  标签：新增 {created_tags} 个，跳过已存在 {skipped_tags} 个")
    print(f"  文章：新增 {created_articles} 篇，跳过已存在 {skipped_articles} 篇")
    print(
        "  示例文章构成："
        f"{sum(1 for item in SAMPLE_ARTICLES if item['status'] == 1)} 篇已发布 + "
        f"{sum(1 for item in SAMPLE_ARTICLES if item['status'] == 0)} 篇草稿"
    )
    print(f"  文章标签关联：新增 {created_links} 条")

    if added_article_titles:
        print("\n本次新增文章：")
        for title in added_article_titles:
            print(f"  + {title}")

    print("\n当前数据库总数：")
    print(f"  blog_category     ：{total_categories} 条")
    print(f"  blog_tag          ：{total_tags} 条")
    print(f"  blog_article      ：{total_articles} 条")
    print(f"  blog_article_tag  ：{total_links} 条")

    print(
        "\n提示：示例封面路径指向 uploads/covers/ 下的占位文件名，"
        "可上传真实封面后替换文章 cover 字段。"
    )
    print("示例数据初始化完成（重复执行不会重复插入，也不会覆盖已有文章）。")

    await engine.dispose()


if __name__ == "__main__":
    configure_console_encoding()
    try:
        asyncio.run(init_data())
    except Exception as exc:  # noqa: BLE001
        print("\n写入示例数据失败：", exc)
        print("请先执行 python scripts/init_db.py 创建四张数据表，并检查 .env 配置。")
        sys.exit(1)
