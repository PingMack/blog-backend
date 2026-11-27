"""标签业务逻辑。"""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import BlogArticle, BlogTag
from app.repositories import article_repository, tag_repository
from app.schemas.tag import TagCreate, TagUpdate


async def list_tags(session: AsyncSession) -> list[BlogTag]:
    return await tag_repository.list_all(session)


async def get_tag_detail(
    session: AsyncSession, slug: str, *, page: int, page_size: int
) -> tuple[BlogTag, list[BlogArticle], int]:
    """标签详情 + 该标签下已发布的文章（分页）。"""
    tag = await tag_repository.get_by_slug(session, slug)
    if tag is None:
        raise NotFoundError("标签不存在")

    articles, total = await article_repository.list_articles(
        session,
        page=page,
        page_size=page_size,
        published_only=True,
        tag_id=tag.id,
    )
    return tag, articles, total


async def create_tag(session: AsyncSession, payload: TagCreate) -> BlogTag:
    if await tag_repository.get_by_name(session, payload.name):
        raise ConflictError("标签名称已存在")
    if await tag_repository.get_by_slug(session, payload.slug):
        raise ConflictError("标签 slug 已存在")

    tag = BlogTag(name=payload.name, slug=payload.slug)
    session.add(tag)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError("标签名称或 slug 已存在") from exc
    return tag


async def update_tag(session: AsyncSession, tag_id: int, payload: TagUpdate) -> BlogTag:
    tag = await tag_repository.get_by_id(session, tag_id)
    if tag is None:
        raise NotFoundError("标签不存在")

    data = payload.model_dump(exclude_unset=True)
    for field in ("name", "slug"):
        if field in data and data[field] is None:
            raise BadRequestError(f"{field} 不能为空")

    if "name" in data:
        existing = await tag_repository.get_by_name(session, data["name"])
        if existing is not None and existing.id != tag_id:
            raise ConflictError("标签名称已存在")
    if "slug" in data:
        existing = await tag_repository.get_by_slug(session, data["slug"])
        if existing is not None and existing.id != tag_id:
            raise ConflictError("标签 slug 已存在")

    for field, value in data.items():
        setattr(tag, field, value)

    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError("标签名称或 slug 已存在") from exc
    return tag


async def delete_tag(session: AsyncSession, tag_id: int) -> None:
    tag = await tag_repository.get_by_id(session, tag_id)
    if tag is None:
        raise NotFoundError("标签不存在")

    # 先删除文章标签关联，文章本身保留
    await tag_repository.delete_article_links(session, tag_id)
    await session.delete(tag)
    await session.commit()
