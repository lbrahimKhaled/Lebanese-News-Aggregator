import asyncio
import logging

from lna_aggregators.summarizer import Summarizer
from lna_db.db.mongo import init_database
from lna_db.models.news import Article, Claim

from lna_crawlers_new.interface.abstract_crawler import AbstractCrawler

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)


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

    def __init__(
        self,
        database_username: str,
        database_password: str,
        mongo_uri_part2: str,
        crawlers: list[AbstractCrawler],
    ) -> None:
        self.crawlers = crawlers
        self.database_username = database_username
        self.database_password = database_password
        self.mongo_uri_part2 = mongo_uri_part2

    async def run_and_save(self) -> None:
        # different crawlers are okay to run without max degree of parallelism
        # since they hit different sources
        try:
            await init_database(
                username=self.database_username,
                password=self.database_password,
                mongo_uri_part2=self.mongo_uri_part2,
            )

            # get all articles for each crawler
            articles_per_crawler: list[list[Article]] = list(
                await asyncio.gather(
                    *[
                        CrawlerRunner.run_crawler(crawler, save_articles=True)
                        for crawler in self.crawlers
                    ]
                )
            )

            # flatten the list
            articles: list[Article] = [
                article for articles in articles_per_crawler for article in articles
            ]
            logging.info(f"found {len(articles)} total articles")

            # claims_per_article: list[list[Claim]] = list(
            #     await asyncio.gather(
            #         *create_tasks_with_max_concurrency(
            #             *[
            #                 CrawlerRunner.generate_claims(article=article, save=True)
            #                 for article in articles
            #             ],
            #             max_concurrency=3,
            #         )
            #     )
            # )
            # claims = [claim for claims in claims_per_article for claim in claims]
            # logging.info(f"generated {len(claims)} claims")

        except Exception:
            logging.exception("run and save failed")

    @staticmethod
    async def run_crawler(
        crawler: AbstractCrawler, save_articles: bool
    ) -> list[Article]:
        # save articles as their generation completes
        logging.info(f"started running {crawler.__class__.__name__}")
        articles = []  # Initialize articles list at the start
        try:
            new_articles = 0
            article_tasks = await crawler.get_artcile_tasks()
            for article_task in asyncio.as_completed(article_tasks):
                article = await article_task
                if article is None:
                    continue
                # skip existing articles.
                existing_article = await Article.find_one(Article.url == article.url)
                if existing_article is None:
                    new_articles += 1
                    if save_articles:
                        await article.save()
                else:
                    # use old article
                    article = existing_article
                articles.append(article)
            logging.info(
                f"done running {crawler.__class__.__name__} "
                f"found {len(articles)} articles with {new_articles} new ones"
            )
        except Exception:
            logging.exception(f"failed running {crawler.__class__.__name__}")
        return articles

    @staticmethod
    async def generate_claims(article: Article, save: bool) -> list[Claim]:
        claims = []
        try:
            summarizer = Summarizer()
            # check if we already have claims for this article
            if (await Claim.find_one(Claim.article_id == article.uuid)) is not None:
                return []

            claims = await summarizer.generate_claims(article=article)
            if save:
                for claim in claims:
                    await claim.save()
        except Exception:
            logging.exception(
                f"runner failed to generate claims for artcile with id {article.uuid}"
            )
        return claims
