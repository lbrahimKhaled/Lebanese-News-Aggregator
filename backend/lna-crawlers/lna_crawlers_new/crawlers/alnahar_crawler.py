import logging
import re
from asyncio import Task
from typing import Optional
from uuid import UUID

import httpx
from bs4 import BeautifulSoup, Tag
from lna_db.models.news import Article, Language
from pyre_extensions import none_throws

from lna_crawlers_new.interface.abstract_crawler import AbstractCrawler
from lna_crawlers_new.utils import (
    create_tasks_with_max_concurrency,
    get_language,
    parse_date_as_local,
)


class AlnaharCrawler(AbstractCrawler):
    """
    AlnaharCrawler will:
    1) First get all the different category pages to scrape from
    2) Then manually crawl everything in every category page
    """

    def __init__(self) -> None:
        self.client = httpx.AsyncClient()
        self.main_url: str = "https://www.annahar.com"
        self.src_uuid: UUID = UUID("f67322c8-069c-43a2-9097-6805d56dd436")
        self.menu_tag: str = "menu"
        self.news_tag: str = "listingItem"
        self.article_class: str = "bodyText bodyContentMainParent"
        self.website_timezone: str = "Asia/Beirut"  # Alnahar is a Lebanese news site

    async def get_artcile_tasks(self) -> list[Task[Optional[Article]]]:
        """
        mainly when manually crawling we would get all the menu main pages and scrape
        from them
        """
        try:
            main_pages_to_scrape = [self.main_url]

            article_tasks: list[Task[Optional[Article]]] = []
            articles: list[Task[list[Task[Optional[Article]]]]] = (
                create_tasks_with_max_concurrency(
                    max_concurrency=3,
                    *[
                        self.get_article_tasks_from_main_page(url)
                        for url in main_pages_to_scrape
                    ],
                )
            )

            for task in articles:
                try:
                    article_tasks.extend(await task)
                except Exception as e:
                    logging.exception(f"Failed to process main page task: {str(e)}")
                    continue

            return article_tasks
        except Exception as e:
            logging.exception(f"Failed to get article tasks: {str(e)}")
            return []

    async def get_article_tasks_from_main_page(
        self, main_page_url: str
    ) -> list[Task[Optional[Article]]]:
        try:
            main_page_response = await self.client.get(
                main_page_url, timeout=40, follow_redirects=True
            )
            html = main_page_response.text

            soup = BeautifulSoup(html, "html.parser")

            article_urls = [
                str(a.get("href"))
                for a in soup.find_all("a", href=re.compile(r"annahar\.com"))
                if isinstance(a, Tag) and a.get("href") is not None
            ]
            article_urls = [url for url in article_urls if url is not None]

            logging.info(f"found {len(article_urls)} urls on {main_page_url}")

            article_tasks: list[Task[Optional[Article]]] = (
                create_tasks_with_max_concurrency(
                    max_concurrency=3,
                    *[self.get_article(url) for url in article_urls],
                )
            )

            return article_tasks
        except Exception as e:
            logging.exception(f"Failed to process main page {main_page_url}: {str(e)}")
            return []

    async def get_article(self, url: str) -> Article | None:
        try:
            response = await self.client.get(url, timeout=30, follow_redirects=True)
            soup = BeautifulSoup(response.text, "html.parser")

            # Title
            title_el = soup.select_one("#articleContent h1.title")
            if title_el is None:
                return None
            title = title_el.get_text(strip=True)

            # Date
            # The date is in the div.date element, e.g. "04-07-2025 | 08:17"
            date_el = none_throws(soup.select_one("#articleContent .date"))
            region_link = date_el.find("a")
            if region_link:
                region_link.extract()  # strip out region
            date_str = date_el.get_text(strip=True)
            # Use parse_date_as_local to properly handle timezone conversion to UTC
            date = parse_date_as_local(date_str, self.website_timezone)

            # Main image URL
            # Inside the first .imgContainer.primary img
            img_el = none_throws(
                soup.select_one("#articleContent .imgContainer.primary img")
            )
            image_url = str(img_el.get("src"))

            # Content
            # Grab all <p> under .bodyContentMainParent and join them
            content_parent = soup.select_one("#articleContent .bodyContentMainParent")
            if content_parent:
                paragraphs = [
                    p.get_text(separator=" ", strip=True)
                    for p in content_parent.find_all("p")
                    if p.get_text(strip=True)
                ]
                content = "\n\n".join(paragraphs)
            else:
                content = None

            language: Language = (
                get_language(content) if content is not None else Language.UNKNOWN
            )

            article = Article(
                source_id=self.src_uuid,
                title=title,
                content=content or "",
                url=url,
                publish_date=date,
                language=language,
                image_url=image_url,
                crawler=self.__class__.__name__,
            )
            return article
        except Exception as e:
            logging.exception(f"Failed to process article with url {url}: {str(e)}")
            return None
