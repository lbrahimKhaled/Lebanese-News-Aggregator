from asyncio import Task
from uuid import UUID
from bs4 import BeautifulSoup
import httpx
from lna_crawlers_new.interface.abstract_crawler import AbstractCrawler
from lna_crawlers_new.utils import create_tasks_with_max_concurrency, normalize_links
from lna_db.models.news import Language
from lna_crawlers_new.utils import unify_dates, normalize_links
from lna_db.models.news import Article
from lna_crawlers_new.utils import get_language
import logging
from datetime import datetime

class AlnaharCrawler(AbstractCrawler):
    """
    AlnaharCrawler will:
    1) First get all the different category pages to scrape from
    2) Then manually crawl everything in every category page
    """

    def __init__(self)-> None:
            self.client =httpx.AsyncClient()
            self.main_url : str = "https://www.annahar.com"
            self.src_uuid: UUID = UUID("f67322c8-069c-43a2-9097-6805d56dd436")
            self.menu_tag: str= "menu"
            self.news_tag: str = "listingItem"
            self.article_class: str = "bodyText bodyContentMainParent"

    
    async def get_artcile_tasks(self)->list[Task[Article]]:
        """
        mainly when manually crawling we would get all the menu main pages and scrape from them so that's what we'll do
        """        
        html = await self.client.get(self.main_url, timeout=10, follow_redirects=True)
        soup = BeautifulSoup(html.text, "html.parser")

        menu_tags = soup.find("div", class_=self.menu_tag)

        category_links = menu_tags.find_all("a", href=True) # type: ignore

        main_pages_to_scrape = normalize_links(self.main_url, category_links)
        
        article_tasks: list[Task[Article]] = []
        articles: list[Task[list[Task[Article]]]] = create_tasks_with_max_concurrency(max_concurrency=3, *[self.article_tasks_for_each_main_page(url) for url in main_pages_to_scrape])

        for task in articles:
            article_tasks.extend(await task)

        return article_tasks
    

    async def article_tasks_for_each_main_page(self, url: str)->list[Task[Article]]:
        main_page_response = await self.client.get(url, timeout=40, follow_redirects=True)
        main_page_content = main_page_response.text
            
        article_tasks = await self.get_article_tasks_main_page_html(main_page_content)
        return article_tasks


    async def get_article_tasks_main_page_html(self, html: str)-> list[Task[Article]]:
        soup = BeautifulSoup(html, "html.parser")

        articles = soup.find_all("div", class_=self.news_tag) #now news has all news that are available on the main page
        
        article_tasks: list[Task[Article]] = create_tasks_with_max_concurrency(
            max_concurrency= 3, *[self.get_article(article) for article in articles if article]
        )

        return article_tasks


    async def get_article(self, tag) -> Article:

        try:
            date = tag.find("div", class_="listingDate").contents[-1]  # .contents will take the content of the direct children of this div as alist
            date = unify_dates(date.strip())
        except:
            date = datetime.now()

        title = tag.find("div", class_="listingTitle")

        link = title.find("a", href=True)
        scrape_link = "no link available"

        if self.main_url not in link['href']:
            scrape_link = str(self.main_url + link ['href'])
        else:
            scrape_link = str(link["href"])

        content, lang = await self.fetch_content(scrape_link)

        try:
            image: str = tag.find("img").get('src')
            if not image:
                image ="no image available"
        except:
            image = "no image available"

        article = Article(
            source_id=self.src_uuid,
            title=title.text,
            content=content,
            url= scrape_link,
            publish_date=date,
            language=lang,
            image_url= image,
            crawler=self.__class__.__name__,
        )
        return article


    async def fetch_content(self, link: str)->tuple:
        text = "no content available"
        try:
            html = await self.client.get(link, timeout= 30, follow_redirects=True)
            soup =  BeautifulSoup(html.text, "html.parser")
            content = soup.find("div", class_= self.article_class)
            if content : text = str(content.text)
            language: Language = get_language(text)
            return text, language
        except:
            logging.info("unattainable article")
            return text, Language.UNKNOWN