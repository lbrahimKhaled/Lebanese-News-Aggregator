import asyncio

from lna_db.models.news import Article

from lna_crawlers_new.interface.abstract_crawler import AbstractCrawler


class CrawlerRunner:
    """
    function_app will look something like that:

    mayadeen_crawler = MayadeenCralwer()
    alnahar_crawler = AlNaharCrawler()
    ...

    crawler_engine = CrawlerEngine(
        [
            mayadeen_crawler,
            alnahar_crawler,
            ...
        ]
    )

    await crawler_engine.run_and_save()
    """

    def __init__(self, crawlers: list[AbstractCrawler]) -> None:
        self.crawlers = crawlers

    async def run_and_save(self) -> None:
        # different crawlers are okay to run without max degree of parallelism
        # since they hit different sources
        await asyncio.gather(
            *[
                CrawlerRunner.run_crawler(crawler, save_articles=True)
                for crawler in self.crawlers
            ]
        )

    @staticmethod
    async def run_crawler(
        crawler: AbstractCrawler, save_articles: bool
    ) -> list[Article]:
        # save articles as their generation completes
        articles = []
        article_tasks = await crawler.get_artcile_tasks()
        for article_task in asyncio.as_completed(article_tasks):
            article = await article_task
            if save_articles:
                await article.save()
            articles.append(article)
        return articles
