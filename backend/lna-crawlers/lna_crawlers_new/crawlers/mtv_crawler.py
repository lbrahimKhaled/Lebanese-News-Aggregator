import uuid
from asyncio import Task
from typing import Any, Optional
from uuid import UUID

import httpx
from langdetect import detect
from lna_db.core.types import Language
from lna_db.models.news import Article

from lna_crawlers_new.interface.abstract_crawler import AbstractCrawler
from lna_crawlers_new.utils import (
    create_tasks_with_max_concurrency,
    parse_date_as_local,
)


class MtvCrawler(AbstractCrawler):
    """
    MTV crawler will do a call on the websites JSON API and then read the json and
    will get the news for each article
    """

    def __init__(self) -> None:
        self.client = httpx.AsyncClient()
        self.api: str = "https://vodapi.mtv.com.lb/api/Service/GetArticlesByNewsSectionID?id=-1&authorId=-1&start=0&end=20&keywordId=-1&onlyWithSource=false&type=&platform=&isLatin=false"
        self.uuid: UUID = UUID(int=2)
        self.article_tag: str = "websiteUrl"
        self.date_tag: str = "date"
        self.content_tag: str = "_pragraphs"
        self.website_timezone: str = "Asia/Beirut"  # MTV is a Lebanese news site

    async def get_artcile_tasks(self) -> list[Task[Optional[Article]]]:
        response = await self.client.get(self.api)
        data = response.json()

        articles = data.get("articles", [])

        article_tasks: list[Task[Optional[Article]]] = (
            create_tasks_with_max_concurrency(
                max_concurrency=3, *[self.get_article(article) for article in articles]
            )
        )
        return article_tasks

    async def get_article(self, article: dict[str, Any]) -> Optional[Article]:
        try:
            id = uuid.uuid4()

            title = "No title"
            title = article["name"]

            image_url = ""
            image_url = article.get("mainImage", "").split("?")[
                0
            ]  # not added as a member since it is specific very specific

            url: str = article[self.article_tag]

            # Parse date as local timezone of the website
            date_result = parse_date_as_local(
                article[self.date_tag], self.website_timezone
            )

            content = "no content available"
            if article["hasDescription"]:
                content = article["description"]

            code = detect(title)

            lang = (
                Language.UNKNOWN
                if code not in Language.__members__.values()
                else Language(code)
            )
            article_result = Article(
                uuid=id,
                url=url,
                source_id=self.uuid,
                content=content,
                language=lang,
                title=title,
                publish_date=date_result,
                crawler=self.__class__.__name__,
                image_url=image_url,
            )
            return article_result
        except Exception:
            return None
