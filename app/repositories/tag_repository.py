"""标签数据库操作。"""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BlogArticleTag, BlogTag


async def list_all(session: AsyncSession) -> list[BlogTag]:
    result = await session.execute(select(BlogTag).order_by(BlogTag.id.asc()))
    return list(result.scalars().all())


async def get_by_id(session: AsyncSession, tag_id: int) -> BlogTag | None:
    return await session.get(BlogTag, tag_id)


async def get_by_slug(session: AsyncSession, slug: str) -> BlogTag | None:
    result = await session.execute(select(BlogTag).where(BlogTag.slug == slug))
    return result.scalar_one_or_none()


async def get_by_name(session: AsyncSession, name: str) -> BlogTag | None:
    result = await session.execute(select(BlogTag).where(BlogTag.name == name))
    return result.scalar_one_or_none()


async def get_by_ids(session: AsyncSession, tag_ids: list[int]) -> list[BlogTag]:
    if not tag_ids:
        return []
    result = await session.execute(select(BlogTag).where(BlogTag.id.in_(tag_ids)))
    return list(result.scalars().all())


async def delete_article_links(session: AsyncSession, tag_id: int) -> None:
    """删除标签前先清理关联表记录。"""
    await session.execute(
        delete(BlogArticleTag).where(BlogArticleTag.tag_id == tag_id)
    )
