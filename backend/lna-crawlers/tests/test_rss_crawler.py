import os
import unittest
from unittest.mock import AsyncMock

from lna_crawlers_new.crawlers.aljadeed_crawler import AlJadeedCrawler
from lna_db.db.mock_db import init_mock_db


class TestRssCrawler(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        """Override FastAPI's get_database() dependency before each test."""
        # Initialize the mock database
        await init_mock_db()

    async def test_get_article_tasks_from_response_al_jadeed(self) -> None:
        crawler = AlJadeedCrawler()
        crawler.get_article = AsyncMock()
        rss_response = ""
        test_file_path = os.path.join(
            os.path.dirname(__file__), "test_data", "aljadeed_rss.txt"
        )
        with open(test_file_path, encoding="utf-8") as f:
            rss_response = f.read()
        article_tasks = await crawler.get_article_tasks_from_response(rss_response)
        self.assertEqual(20, len(article_tasks))
