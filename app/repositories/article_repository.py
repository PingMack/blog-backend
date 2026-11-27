"""文章数据库操作。"""

from __future__ import annotations

from sqlalchemy import Select, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BlogArticle, BlogArticleTag


def _apply_filters(
    stmt: Select,
    *,
    published_only: bool = False,
    status: int | None = None,
    category_id: int | None = None,
    tag_id: int | None = None,
    keyword: str | None = None,
) -> Select:
    """给查询语句追加筛选条件（列表查询和计数查询共用）。"""
    if published_only:
        stmt = stmt.where(BlogArticle.status == 1)
    if status is not None:
        stmt = stmt.where(BlogArticle.status == status)
    if category_id is not None:
        stmt = stmt.where(BlogArticle.category_id == category_id)
    if tag_id is not None:
        stmt = stmt.join(
            BlogArticleTag, BlogArticleTag.article_id == BlogArticle.id
        ).where(BlogArticleTag.tag_id == tag_id)
    if keyword:
        # autoescape=True 会转义用户输入中的 % 和 _，避免通配符注入
        stmt = stmt.where(BlogArticle.title.contains(keyword, autoescape=True))
    return stmt


async def list_articles(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    published_only: bool = False,
    status: int | None = None,
    category_id: int | None = None,
    tag_id: int | None = None,
    keyword: str | None = None,
) -> tuple[list[BlogArticle], int]:
    """分页查询文章，返回 (文章列表, 总数)。"""
    count_stmt = _apply_filters(
        select(func.count(BlogArticle.id)).select_from(BlogArticle),
        published_only=published_only,
        status=status,
        category_id=category_id,
        tag_id=tag_id,
        keyword=keyword,
    )
    total = (await session.execute(count_stmt)).scalar_one()

    stmt = _apply_filters(
        select(BlogArticle),
        published_only=published_only,
        status=status,
        category_id=category_id,
        tag_id=tag_id,
        keyword=keyword,
    )
    # 发布时间倒序；草稿没有发布时间，排在后面
    stmt = (
        stmt.order_by(BlogArticle.published_at.desc(), BlogArticle.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all()), total


async def get_by_id(session: AsyncSession, article_id: int) -> BlogArticle | None:
    return await session.get(BlogArticle, article_id)


async def get_by_slug(session: AsyncSession, slug: str) -> BlogArticle | None:
    result = await session.execute(select(BlogArticle).where(BlogArticle.slug == slug))
    return result.scalar_one_or_none()


async def get_published_by_slug(session: AsyncSession, slug: str) -> BlogArticle | None:
    result = await session.execute(
        select(BlogArticle).where(BlogArticle.slug == slug, BlogArticle.status == 1)
    )
    return result.scalar_one_or_none()


async def slug_exists(
    session: AsyncSession, slug: str, exclude_id: int | None = None
) -> bool:
    stmt = select(BlogArticle.id).where(BlogArticle.slug == slug)
    if exclude_id is not None:
        stmt = stmt.where(BlogArticle.id != exclude_id)
    return (await session.execute(stmt.limit(1))).scalar_one_or_none() is not None


async def increment_view_count(session: AsyncSession, article_id: int) -> None:
    """原子自增阅读次数，避免并发时读到旧值再写回。"""
    # synchronize_session=False：不要让 SQLAlchemy 同时修改内存中的对象，
    # 由 service 层在 commit 后自行 +1，避免重复计数。
    await session.execute(
        update(BlogArticle)
        .where(BlogArticle.id == article_id)
        .values(view_count=BlogArticle.view_count + 1)
        .execution_options(synchronize_session=False)
    )


async def list_published_for_archive(session: AsyncSession) -> list[BlogArticle]:
    """查询所有已发布文章，用于在 Python 中按年月分组。"""
    result = await session.execute(
        select(BlogArticle)
        .where(BlogArticle.status == 1, BlogArticle.published_at.is_not(None))
        .order_by(BlogArticle.published_at.desc(), BlogArticle.id.desc())
    )
    return list(result.scalars().all())
