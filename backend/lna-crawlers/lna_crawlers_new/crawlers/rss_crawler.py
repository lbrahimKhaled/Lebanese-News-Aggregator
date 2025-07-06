import logging
from abc import abstractmethod
from asyncio import Task
from datetime import UTC, datetime
from typing import Optional
from uuid import UUID

import feedparser
import httpx
from bs4 import BeautifulSoup
from feedparser import FeedParserDict
from lna_db.models.news import Article

from lna_crawlers_new.interface.abstract_crawler import AbstractCrawler
from lna_crawlers_new.utils import (
    create_tasks_with_max_concurrency,
    get_language,
    parse_date_as_local,
)


class RssCrawler(AbstractCrawler):
    """
    mayadeen_rss_crawler = RssCrawler(
        feed_url = "https://www.almayadeen.net/feed.rss",
        src_uuid = "8310fb18-4420-4cac-9330-9b178b8264dc",
        ...
    )
    """

    def __init__(
        self,
        feed_url: str,
        src_uuid: UUID,
        publish_date_tag: str = "published",
        title_tag: str = "title",
        max_entries_to_process: int | None = None,
        website_timezone: str = "Asia/Beirut",
    ) -> None:
        self.client = httpx.AsyncClient()
        self.feed_url = feed_url
        self.src_uuid = src_uuid
        self.publish_date_tag = publish_date_tag
        self.title_tag = title_tag
        self.max_entries_to_process = max_entries_to_process
        self.website_timezone = website_timezone

    @abstractmethod
    async def get_main_content(self, soup: BeautifulSoup) -> str:
        raise NotImplementedError()

    async def get_image_url(self, entry: FeedParserDict, soup: BeautifulSoup) -> str:
        # 1) Media RSS <media:content>
        media_content = entry.get("media_content", [])
        if media_content and isinstance(media_content, list) and media_content:
            url = media_content[0].get("url")
            if isinstance(url, str):
                return url

        # 2) entry.enclosures (RSS <enclosure>)
        enclosures = entry.get("enclosures", [])
        if enclosures and isinstance(enclosures, list) and enclosures:
            href = enclosures[0].get("href")
            if isinstance(href, str):
                return href

        # 3) links rel="enclosure"
        links = entry.get("links", [])
        if links and isinstance(links, list):
            for link in links:
                rel = link.get("rel")
                tp = link.get("type")
                if (
                    isinstance(rel, str)
                    and rel == "enclosure"
                    and isinstance(tp, str)
                    and tp.startswith("image")
                ):
                    href = link.get("href")
                    if isinstance(href, str):
                        return href

        return ""

    async def get_artcile_tasks(self) -> list[Task[Optional[Article]]]:
        resp = await self.client.get(self.feed_url)
        resp.raise_for_status()
        article_tasks = await self.get_article_tasks_from_response(
            rss_response=resp.text
        )
        return article_tasks

    async def get_article_tasks_from_response(
        self, rss_response: str
    ) -> list[Task[Optional[Article]]]:
        feed = feedparser.parse(rss_response)
        logging.info(
            f"feed parser fetched {len(feed.entries)} entries for url {self.feed_url}"
        )

        entries = feed.entries
        if self.max_entries_to_process is not None:
            entries = entries[: self.max_entries_to_process]

        async def safe_get_article(entry: FeedParserDict) -> Optional[Article]:
            try:
                return await self.get_article(entry)
            except Exception as e:
                logging.exception(f"Failed to process article '{entry}': {str(e)}")
                return None

        article_tasks: list[Task[Optional[Article]]] = (
            create_tasks_with_max_concurrency(
                max_concurrency=3, *[safe_get_article(entry) for entry in entries]
            )
        )

        return article_tasks

    async def get_article(self, entry: FeedParserDict) -> Article:
        url = str(entry.get("link", ""))
        title = str(entry.get(self.title_tag, "No title"))

        # Handle publish date - treat as local timezone of the website
        publish_date_str = entry.get(self.publish_date_tag)
        if isinstance(publish_date_str, str):
            try:
                publish_date = parse_date_as_local(
                    publish_date_str, self.website_timezone
                )
            except (TypeError, ValueError):
                publish_date = datetime.now(UTC)
        else:
            publish_date = datetime.now(UTC)

        # TODO: add retries
        response = await self.client.get(url, timeout=10, follow_redirects=True)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

        image_url = await self.get_image_url(entry=entry, soup=soup)
        content = await self.get_main_content(soup=soup)

        return Article(
            source_id=self.src_uuid,
            title=title,
            content=content,
            url=url,
            publish_date=publish_date,
            language=get_language(content),
            image_url=image_url,
            crawler=self.__class__.__name__,
        )
