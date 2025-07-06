import asyncio
from asyncio import Semaphore, Task
from collections.abc import Coroutine
from datetime import UTC, datetime
from typing import TypeVar

import bs4
from dateutil import parser, tz
from langdetect import LangDetectException, detect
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
        if "http" not in str(link["href"]):
            return_urls.append(main_url + str(link["href"]))
        else:
            return_urls.append(str(link["href"]))  # type: ignore
    return return_urls


def parse_date_as_local(
    date_str: str, website_timezone: str = "Asia/Beirut"
) -> datetime:
    """
    Parse a date string as if it's in the local timezone of the website.
    Default timezone is Asia/Beirut (Lebanon) since most crawlers are for Lebanese
    news sites.

    Args:
        date_str: The date string to parse
        website_timezone: The timezone of the website (default: Asia/Beirut)

    Returns:
        datetime object in UTC (converted from local timezone)
    """

    try:
        # First, try to parse the specific format used by Alnahar: "dd-mm-yyyy | hh:mm"
        if " | " in date_str and date_str.count("-") == 2:
            try:
                parsed_date = datetime.strptime(date_str, "%d-%m-%Y | %H:%M")
            except ValueError:
                # If the specific format fails, fall back to dateutil.parser
                parsed_date = parser.parse(date_str, default=datetime.now(UTC))
        else:
            # Parse the date string as naive datetime (no timezone info)
            parsed_date = parser.parse(date_str, default=datetime.now(UTC))

        # If the parsed date already has timezone info, return it as is
        if parsed_date.tzinfo is not None:
            return parsed_date

        # Otherwise, treat it as local time in the website's timezone
        local_tz = tz.gettz(website_timezone)
        if local_tz is None:
            # Fallback to UTC if timezone is not found
            return parsed_date.replace(tzinfo=UTC)

        # Set the timezone to the website's local timezone
        local_date = parsed_date.replace(tzinfo=local_tz)

        # Convert to UTC for storage
        return local_date.astimezone(UTC)

    except Exception:
        # Fallback to current time in UTC
        return datetime.now(UTC)


def get_language(content: str) -> Language:
    """
    Detect the language of the given content using the langdetect library.

    Args:
        content: The text content to analyze

    Returns:
        Language: The detected language (ENGLISH, ARABIC, or UNKNOWN)
    """
    if not content or not content.strip():
        return Language.UNKNOWN

    try:
        # Detect language using langdetect
        detected_lang = detect(content)

        # Map detected language codes to our Language enum
        if detected_lang == "en":
            return Language.ENGLISH
        elif detected_lang == "ar":
            return Language.ARABIC
        else:
            return Language.UNKNOWN

    except LangDetectException:
        # Fallback to UNKNOWN if detection fails
        return Language.UNKNOWN
