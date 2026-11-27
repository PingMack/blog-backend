"""分类数据库操作。"""

from __future__ import annotations

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BlogArticle, BlogCategory


async def list_all(session: AsyncSession) -> list[BlogCategory]:
    result = await session.execute(
        select(BlogCategory).order_by(BlogCategory.sort.asc(), BlogCategory.id.asc())
    )
    return list(result.scalars().all())


async def get_by_id(session: AsyncSession, category_id: int) -> BlogCategory | None:
    return await session.get(BlogCategory, category_id)


async def get_by_slug(session: AsyncSession, slug: str) -> BlogCategory | None:
    result = await session.execute(
        select(BlogCategory).where(BlogCategory.slug == slug)
    )
    return result.scalar_one_or_none()


async def get_by_name(session: AsyncSession, name: str) -> BlogCategory | None:
    result = await session.execute(
        select(BlogCategory).where(BlogCategory.name == name)
    )
    return result.scalar_one_or_none()


async def detach_articles(session: AsyncSession, category_id: int) -> None:
    """删除分类前，把该分类下文章的 category_id 置空（保留文章）。"""
    await session.execute(
        update(BlogArticle)
        .where(BlogArticle.category_id == category_id)
        .values(category_id=None)
    )
