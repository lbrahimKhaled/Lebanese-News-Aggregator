import asyncio
from asyncio import Semaphore, Task
from collections.abc import Coroutine
from typing import TypeVar

from lna_db.core.types import Language

T = TypeVar("T")


def create_tasks_with_max_concurrency(
    *coros: Coroutine[None, None, T],
    max_concurrency: int,
) -> list[Task[T]]:
    """
    Schedule all given coroutines as tasks but ensure no more than
    `max_concurrency` are running at the same time.
    """
    semaphore: Semaphore = Semaphore(max_concurrency)

    async def sem_coro(coro: Coroutine[None, None, T]) -> T:
        async with semaphore:
            return await coro

    return [asyncio.create_task(sem_coro(c)) for c in coros]


def get_language(content: str) -> Language:
    # Common words in English articles
    dict_eng = {
        "the",
        "a",
        "an",
        "in",
        "on",
        "at",
        "by",
        "for",
        "with",
        "from",
        "to",
        "of",
        "and",
        "but",
        "or",
        "because",
        "if",
        "he",
        "she",
        "it",
        "they",
        "we",
        "you",
        "I",
        "is",
        "are",
        "was",
        "were",
        "have",
        "has",
        "do",
        "does",
        "can",
        "will",
        "time",
        "person",
        "year",
        "way",
        "day",
        "thing",
        "man",
        "world",
        "very",
        "not",
        "also",
        "more",
        "so",
    }

    # Common words in Arabic articles (Arabic script)
    dict_ar = {
        "ال",
        "في",
        "على",
        "من",
        "إلى",
        "مع",
        "و",
        "أو",
        "لكن",
        "لأن",
        "هو",
        "هي",
        "نحن",
        "أنتم",
        "كان",
        "يكون",
        "قال",
        "فعل",
        "وقت",
        "إنسان",
        "يوم",
        "عام",
        "جدًا",
        "ليس",
        "أيضًا",
    }
    for word in content.split():
        if word in dict_eng:
            return Language.ENGLISH
        elif word in dict_ar:
            return Language.ARABIC
    return Language.UNKNOWN
