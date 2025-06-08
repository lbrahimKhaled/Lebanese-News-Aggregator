import asyncio
from asyncio import Semaphore, Task
from collections.abc import Coroutine
from typing import TypeVar
import bs4
from datetime import datetime, UTC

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


def normalize_links(main_url: str, list_urls: list[bs4.element.Tag]) -> list[str]:
    return_urls: list[str] = []
    for link in list_urls:
        if main_url not in str(link['href']):
            return_urls.append(main_url + str(link['href']))  
    return return_urls

def unify_dates(date_i: str) -> datetime:
    """
    The expected input is a string of on of the 2 following forms:
    1) "30-05-2025 | 19:01"
    2) "May 30" (N.B. this is a minority of the articles)

    """

    month_dict = {
        "January": 1,
        "February": 2,
        "March": 3,
        "April": 4,
        "May": 5,
        "June": 6,
        "July": 7,
        "August": 8,
        "September": 9,
        "October": 10,
        "November": 11,
        "December": 12,
    }

    if date_i.split()[0] in month_dict:
        date = datetime(
            2025,
            month_dict[date_i.split()[0]],
            int(date_i.split()[1]),
            datetime.now().hour,
            0,
            0,
            tzinfo=UTC,
        )  # hours and minutes are not available
        return date
    
    try:
        day_month_year = date_i.split("|")[0].split(":")
        hour_minute = date_i.split("|")[1]
        date = datetime(
            int(day_month_year[0].split("-")[2]),
            int(day_month_year[0].split("-")[1]),
            int(day_month_year[0].split("-")[0]),
            int(hour_minute.split(":")[0]),
            int(hour_minute.split(":")[1]),
            0,
            tzinfo=UTC,
        )
        return date
    
    except:
        return datetime.now()
    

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
