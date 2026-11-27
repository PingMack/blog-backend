"""文章业务逻辑。"""

from __future__ import annotations

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestError, ConflictError, NotFoundError
from app.models import BlogArticle, BlogCategory, BlogTag
from app.repositories import article_repository, category_repository, tag_repository
from app.schemas.article import ArticleCreate, ArticleUpdate
from app.utils.time import utcnow

# 修改时不允许显式传入 null 的字段
_NON_NULLABLE_FIELDS = ("title", "slug", "content", "status")


async def _load_tags(session: AsyncSession, tag_ids: list[int]) -> list[BlogTag]:
    """根据 ID 加载标签，保持传入顺序，并校验标签是否都存在。"""
    # dict.fromkeys 去重且保持顺序
    unique_ids = list(dict.fromkeys(tag_ids))
    if not unique_ids:
        return []

    tags = await tag_repository.get_by_ids(session, unique_ids)
    found = {tag.id: tag for tag in tags}
    missing = [tag_id for tag_id in unique_ids if tag_id not in found]
    if missing:
        raise BadRequestError(f"标签不存在: {missing}")
    return [found[tag_id] for tag_id in unique_ids]


async def _get_category_or_404(session: AsyncSession, category_id: int) -> BlogCategory:
    category = await category_repository.get_by_id(session, category_id)
    if category is None:
        raise NotFoundError("分类不存在")
    return category


def _clean_keyword(keyword: str | None) -> str | None:
    if keyword is None:
        return None
    keyword = keyword.strip()
    return keyword or None


async def list_public_articles(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    category_slug: str | None = None,
    tag_slug: str | None = None,
    keyword: str | None = None,
) -> tuple[list[BlogArticle], int]:
    """前台文章列表：只返回已发布文章。"""
    category_id = None
    if category_slug:
        category = await category_repository.get_by_slug(session, category_slug)
        if category is None:
            raise NotFoundError("分类不存在")
        category_id = category.id

    tag_id = None
    if tag_slug:
        tag = await tag_repository.get_by_slug(session, tag_slug)
        if tag is None:
            raise NotFoundError("标签不存在")
        tag_id = tag.id

    return await article_repository.list_articles(
        session,
        page=page,
        page_size=page_size,
        published_only=True,
        category_id=category_id,
        tag_id=tag_id,
        keyword=_clean_keyword(keyword),
    )


async def get_public_article(session: AsyncSession, slug: str) -> BlogArticle:
    """前台文章详情，并增加阅读次数。"""
    article = await article_repository.get_published_by_slug(session, slug)
    if article is None:
        raise NotFoundError("文章不存在")

    await article_repository.increment_view_count(session, article.id)
    await session.commit()
    # 数据库里已经 +1，同步到当前对象以便响应返回最新值
    article.view_count += 1
    return article


async def list_admin_articles(
    session: AsyncSession,
    *,
    page: int,
    page_size: int,
    status: int | None = None,
    category_id: int | None = None,
    tag_id: int | None = None,
    keyword: str | None = None,
) -> tuple[list[BlogArticle], int]:
    """后台文章列表：草稿和已发布都可以查询。"""
    return await article_repository.list_articles(
        session,
        page=page,
        page_size=page_size,
        status=status,
        category_id=category_id,
        tag_id=tag_id,
        keyword=_clean_keyword(keyword),
    )


async def get_admin_article(session: AsyncSession, article_id: int) -> BlogArticle:
    article = await article_repository.get_by_id(session, article_id)
    if article is None:
        raise NotFoundError("文章不存在")
    return article


async def create_article(session: AsyncSession, payload: ArticleCreate) -> BlogArticle:
    if await article_repository.slug_exists(session, payload.slug):
        raise ConflictError("文章 slug 已存在")

    # 直接赋值 category 关联对象，而不是只赋值 category_id，
    # 这样响应序列化时不会触发异步懒加载（MissingGreenlet）。
    category = None
    if payload.category_id is not None:
        category = await _get_category_or_404(session, payload.category_id)

    tags = await _load_tags(session, payload.tag_ids)

    article = BlogArticle(
        title=payload.title,
        slug=payload.slug,
        summary=payload.summary,
        content=payload.content,
        cover=payload.cover,
        category=category,
        status=payload.status,
        published_at=utcnow() if payload.status == 1 else None,
        tags=tags,
    )
    session.add(article)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError("文章 slug 已存在") from exc
    return article


async def update_article(
    session: AsyncSession, article_id: int, payload: ArticleUpdate
) -> BlogArticle:
    article = await get_admin_article(session, article_id)
    # exclude_unset=True：只更新客户端真正传了的字段
    data = payload.model_dump(exclude_unset=True)
    tag_ids = data.pop("tag_ids", None)

    for field in _NON_NULLABLE_FIELDS:
        if field in data and data[field] is None:
            raise BadRequestError(f"{field} 不能为空")

    if "slug" in data and await article_repository.slug_exists(
        session, data["slug"], exclude_id=article_id
    ):
        raise ConflictError("文章 slug 已存在")

    # 分类需要赋关联对象；显式传 null 表示清空分类
    if "category_id" in data:
        category_id = data.pop("category_id")
        article.category = (
            await _get_category_or_404(session, category_id)
            if category_id is not None
            else None
        )

    for field, value in data.items():
        setattr(article, field, value)

    # 发布时如果没有发布时间，补上当前时间；取消发布不清空历史发布时间
    if data.get("status") == 1 and article.published_at is None:
        article.published_at = utcnow()

    if tag_ids is not None:
        article.tags = await _load_tags(session, tag_ids)

    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise ConflictError("文章 slug 已存在") from exc
    return article


async def update_article_status(
    session: AsyncSession, article_id: int, status: int
) -> BlogArticle:
    article = await get_admin_article(session, article_id)
    article.status = status
    if status == 1 and article.published_at is None:
        article.published_at = utcnow()
    await session.commit()
    return article


async def delete_article(session: AsyncSession, article_id: int) -> None:
    article = await get_admin_article(session, article_id)
    # ORM 会删除已加载的标签关联；数据库外键 ON DELETE CASCADE 作为兜底
    await session.delete(article)
    await session.commit()
