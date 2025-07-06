import logging
from asyncio import Task
from datetime import UTC, datetime
from typing import Optional
from uuid import UUID

import httpx
from bs4 import BeautifulSoup, Tag
from bs4.element import NavigableString
from lna_db.models.news import Article, Language

from lna_crawlers_new.interface.abstract_crawler import AbstractCrawler
from lna_crawlers_new.utils import (
    create_tasks_with_max_concurrency,
    get_language,
    normalize_links,
    unify_dates,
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
            html = await self.client.get(
                self.main_url, timeout=10, follow_redirects=True
            )
            soup = BeautifulSoup(html.text, "html.parser")

            menu_tags = soup.find("div", class_=self.menu_tag)
            if not menu_tags or not isinstance(menu_tags, Tag):
                logging.warning("No menu tags found on main page")
                return []

            category_links = menu_tags.find_all("a", href=True)
            if not category_links:
                logging.warning("No category links found in menu")
                return []

            # Convert ResultSet to list[Tag] for type safety
            tag_links = [link for link in category_links if isinstance(link, Tag)]
            main_pages_to_scrape = normalize_links(self.main_url, tag_links)

            article_tasks: list[Task[Optional[Article]]] = []
            articles: list[Task[list[Task[Optional[Article]]]]] = (
                create_tasks_with_max_concurrency(
                    max_concurrency=3,
                    *[
                        self.article_tasks_for_each_main_page(url)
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

    async def article_tasks_for_each_main_page(
        self, url: str
    ) -> list[Task[Optional[Article]]]:
        try:
            main_page_response = await self.client.get(
                url, timeout=40, follow_redirects=True
            )
            main_page_content = main_page_response.text

            article_tasks = await self.get_article_tasks_main_page_html(
                main_page_content
            )
            return article_tasks
        except Exception as e:
            logging.exception(f"Failed to process main page {url}: {str(e)}")
            return []

    async def get_article_tasks_main_page_html(
        self, html: str
    ) -> list[Task[Optional[Article]]]:
        try:
            soup = BeautifulSoup(html, "html.parser")

            articles = soup.find_all(
                "div", class_=self.news_tag
            )  # now news has all news that are available on the main page

            async def safe_get_article(article: Tag) -> Optional[Article]:
                try:
                    return await self.get_article(article)
                except Exception as e:
                    logging.exception(
                        f"Failed to process article '{article}': {str(e)}"
                    )
                    return None

            article_tasks: list[Task[Optional[Article]]] = (
                create_tasks_with_max_concurrency(
                    max_concurrency=3,
                    *[
                        safe_get_article(article)
                        for article in articles
                        if isinstance(article, Tag)
                    ],
                )
            )

            return article_tasks
        except Exception as e:
            logging.exception(f"Failed to process main page HTML: {str(e)}")
            return []

    async def get_article(self, tag: Tag) -> Article:
        try:
            date_div = tag.find("div", class_="listingDate")
            if date_div and isinstance(date_div, Tag) and date_div.contents:
                date_content = date_div.contents[-1]
                if isinstance(date_content, (NavigableString, str)):
                    date = unify_dates(date_content.strip(), self.website_timezone)
                else:
                    date = datetime.now(UTC)
            else:
                date = datetime.now(UTC)
        except Exception as e:
            logging.warning(f"Failed to parse date, using current time: {str(e)}")
            date = datetime.now(UTC)

        try:
            title_div = tag.find("div", class_="listingTitle")
            if not title_div or not isinstance(title_div, Tag):
                raise ValueError("Title div not found")

            link = title_div.find("a", href=True)
            if not link or not isinstance(link, Tag):
                raise ValueError("Link not found or invalid")

            scrape_link = "no link available"
            href = link.get("href")
            if href and isinstance(href, str):
                if self.main_url not in href:
                    scrape_link = str(self.main_url + href)
                else:
                    scrape_link = href

            content, lang, image = await self.fetch_content(scrape_link)

            article = Article(
                source_id=self.src_uuid,
                title=title_div.text if title_div else "No title",
                content=content,
                url=scrape_link,
                publish_date=date,
                language=lang,
                image_url=image,
                crawler=self.__class__.__name__,
            )
            return article
        except Exception as e:
            logging.exception(f"Failed to process article: {str(e)}")
            raise

    async def fetch_content(self, link: str) -> tuple[str, Language, str]:
        text = "no content available"
        image = "no image available"
        try:
            html = await self.client.get(link, timeout=30, follow_redirects=True)
            soup = BeautifulSoup(html.text, "html.parser")
            content = soup.find("div", class_=self.article_class)
            if content and isinstance(content, Tag):
                text = str(content.text)

                # Find the main article image
                img_container = soup.find("div", class_="imgContainer primary")
                if img_container and isinstance(img_container, Tag):
                    img_tag = img_container.find("img")
                    if img_tag and isinstance(img_tag, Tag):
                        image_src = img_tag.get("src")
                        if isinstance(image_src, str):
                            image = image_src
                        else:
                            image = "no image available"
            language: Language = get_language(text)
            return text, language, image
        except Exception as e:
            logging.exception(f"Failed to fetch content from {link}: {str(e)}")
            return text, Language.UNKNOWN, image
