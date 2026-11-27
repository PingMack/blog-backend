"""分类业务逻辑。"""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import BlogArticle, BlogCategory
from app.repositories import article_repository, category_repository
from app.schemas.category import CategoryCreate, CategoryUpdate


async def list_categories(session: AsyncSession) -> list[BlogCategory]:
    return await category_repository.list_all(session)


async def get_category_detail(
    session: AsyncSession, slug: str, *, page: int, page_size: int
) -> tuple[BlogCategory, list[BlogArticle], int]:
    """分类详情 + 该分类下已发布的文章（分页）。"""
    category = await category_repository.get_by_slug(session, slug)
    if category is None:
        raise NotFoundError("分类不存在")

    articles, total = await article_repository.list_articles(
        session,
        page=page,
        page_size=page_size,
        published_only=True,
        category_id=category.id,
    )
    return category, articles, total


async def create_category(
    session: AsyncSession, payload: CategoryCreate
) -> BlogCategory:
    if await category_repository.get_by_name(session, payload.name):
        raise ConflictError("分类名称已存在")
    if await category_repository.get_by_slug(session, payload.slug):
        raise ConflictError("分类 slug 已存在")

    category = BlogCategory(
        name=payload.name,
        slug=payload.slug,
        description=payload.description,
        sort=payload.sort,
    )
    session.add(category)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError("分类名称或 slug 已存在") from exc
    return category


async def update_category(
    session: AsyncSession, category_id: int, payload: CategoryUpdate
) -> BlogCategory:
    category = await category_repository.get_by_id(session, category_id)
    if category is None:
        raise NotFoundError("分类不存在")

    data = payload.model_dump(exclude_unset=True)
    for field in ("name", "slug", "sort"):
        if field in data and data[field] is None:
            raise BadRequestError(f"{field} 不能为空")

    if "name" in data:
        existing = await category_repository.get_by_name(session, data["name"])
        if existing is not None and existing.id != category_id:
            raise ConflictError("分类名称已存在")
    if "slug" in data:
        existing = await category_repository.get_by_slug(session, data["slug"])
        if existing is not None and existing.id != category_id:
            raise ConflictError("分类 slug 已存在")

    for field, value in data.items():
        setattr(category, field, value)

    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError("分类名称或 slug 已存在") from exc
    return category


async def delete_category(session: AsyncSession, category_id: int) -> None:
    category = await category_repository.get_by_id(session, category_id)
    if category is None:
        raise NotFoundError("分类不存在")

    # 分类下的文章保留，只把分类置空
    await category_repository.detach_articles(session, category_id)
    await session.delete(category)
    await session.commit()
