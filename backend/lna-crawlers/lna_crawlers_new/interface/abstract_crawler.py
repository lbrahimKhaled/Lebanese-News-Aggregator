from abc import ABC, abstractmethod
from asyncio import Task
from typing import Optional

from lna_db.models.news import Article


class AbstractCrawler(ABC):
    @abstractmethod
    async def get_artcile_tasks(self) -> list[Task[Optional[Article]]]:
        """
        Returns a list of Article Tasks
        The idea is that a crawler should not wait until all articles are generated
        before sending them back to the crawling engine.

        Instead it should create tasks, the engine will process them as they complete
        and it will save them to DB.

        If insetad we return a list of Articles here, then we cannot save an article
        before generating all of them. By returning tasks, we can spread the load on the
        DB.

        Tasks can return None if the article processing failed. These will be filtered
        out by the crawling engine.
        """
        raise NotImplementedError()
