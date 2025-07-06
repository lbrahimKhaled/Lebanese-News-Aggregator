from uuid import UUID

from bs4 import BeautifulSoup
from bs4.element import Tag

from lna_crawlers_new.crawlers.rss_crawler import RssCrawler


class MayadeenCrawler(RssCrawler):
    def __init__(
        self,
        max_entries_to_process: int | None = None,
    ) -> None:
        super().__init__(
            feed_url="https://www.almayadeen.net/feed.rss",
            src_uuid=UUID("8310fb18-4420-4cac-9330-9b178b8264dc"),
            max_entries_to_process=max_entries_to_process,
            website_timezone="Asia/Beirut",  # Mayadeen is a Lebanese news site
        )

    async def get_main_content(self, soup: BeautifulSoup) -> str:
        # 0) Try to grab the new-style summary <p class="lg_para summary">
        summary_tag = soup.find("p", class_="lg_para summary")
        if summary_tag:
            main_content = summary_tag.get_text(strip=True)
        else:
            # 1) Fallback to the old span
            span = soup.find(
                "span", id="ctl00_MainContent_ArticleDetailsDescription21_lblShortDesc"
            )
            main_content = span.get_text(strip=True) if span else ""

        # 4) Build the rest of the body (old or new)
        body = self.extract_p_content(soup) or self.extract_post_details(soup) or ""

        # 5) Print out
        full_content = "\n\n".join([c for c in (main_content, body) if c])
        return full_content

    # 2) Old-style <div class="p-content">
    def extract_p_content(self, soup: BeautifulSoup) -> str:
        container = soup.find("div", class_="p-content")
        if not container or not isinstance(container, Tag):
            return ""

        # selectors to strip out
        remove_selectors = [
            "ul.content-media-wrapper",
            "div.dual-related",
            "div[data-widget-id]",
            "blockquote.instagram-media",
            "script",
            "controlinjection",
            "br",
        ]
        for sel in remove_selectors:
            for tag in container.select(sel):
                tag.decompose()

        paras = [p.get_text(strip=True) for p in container.find_all("p")]
        return "\n\n".join(paras) if paras else ""

    # 3) New-style <div class="post-wrapper post-details"> body (excluding summary)
    def extract_post_details(self, soup: BeautifulSoup) -> str:
        wrapper = soup.find("div", class_="post-wrapper post-details")
        if not wrapper or not isinstance(wrapper, Tag):
            return ""

        # We've already grabbed the summary; now grab everything else in the article
        # -content-wrap
        content_wrap = wrapper.find("div", class_="article-content-wrap")
        if not content_wrap or not isinstance(content_wrap, Tag):
            return ""

        # Remove the title & summary so they don't duplicate
        for sel in ["h1", "p.lg_para.summary"]:
            for tag in content_wrap.select(sel):
                tag.decompose()

        # Clean up any leftover embeds/widgets
        for sel in [
            "ul.content-media-wrapper",
            "div.dual-related",
            "div[data-widget-id]",
            "blockquote.instagram-media",
            "script",
            "controlinjection",
            "br",
        ]:
            for tag in content_wrap.select(sel):
                tag.decompose()

        paras = [p.get_text(strip=True) for p in content_wrap.find_all("p")]
        return "\n\n".join(paras) if paras else ""
