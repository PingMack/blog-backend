"""文章归档业务逻辑。"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import article_repository


async def get_archives(session: AsyncSession) -> list[dict[str, Any]]:
    """按发布时间的年月归档已发布文章。

    个人博客数据量很小，直接一次查询后在 Python 中分组，
    避免使用 MySQL 特有的日期函数（测试环境用 SQLite 也能通过）。
    """
    articles = await article_repository.list_published_for_archive(session)

    groups: dict[tuple[int, int], list] = {}
    for article in articles:
        if article.published_at is None:  # 理论上不会出现，防御性判断
            continue
        key = (article.published_at.year, article.published_at.month)
        groups.setdefault(key, []).append(article)

    # 按年月倒序
    return [
        {
            "year": year,
            "month": month,
            "count": len(items),
            "articles": items,
        }
        for (year, month), items in sorted(groups.items(), reverse=True)
    ]
