from uuid import UUID

from bs4 import BeautifulSoup, Tag

from lna_crawlers_new.crawlers.rss_crawler import RssCrawler


class AlJadeedCrawler(RssCrawler):
    def __init__(
        self,
        max_entries_to_process: int | None = None,
    ) -> None:
        super().__init__(
            feed_url="https://www.aljadeed.tv/Rss/latest-news",
            src_uuid=UUID("edb438a3-9eaf-4399-9add-c79ac5e45d40"),
            max_entries_to_process=max_entries_to_process,
            website_timezone="Asia/Beirut",  # AlJadeed is a Lebanese news site
        )

    async def get_main_content(self, soup: BeautifulSoup) -> str:
        span = soup.find(
            "span", id="ctl00_MainContent_ArticleDetailsDescription21_lblShortDesc"
        )
        short_desc = span.get_text(strip=True) if span is not None else ""
        long_desc = ""

        div = soup.find("div", class_="LongDesc")
        if div and isinstance(div, Tag):
            # Remove non relevant stuff
            selectors = [
                "div[data-widget-id]",
                "blockquote.instagram-media",
                "script",
                "controlinjection",
                "br",
            ]
            for sel in selectors:
                for tag in div.select(sel):
                    tag.decompose()
            # Now get only the remaining plain text
            long_desc = div.get_text(separator="\n", strip=True)
        return short_desc + long_desc
