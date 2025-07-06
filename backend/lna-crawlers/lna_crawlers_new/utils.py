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


def unify_dates(date_i: str, website_timezone: str = "Asia/Beirut") -> datetime:
    """
    The expected input is a string of one of the 2 following forms:
    1) "30-05-2025 | 19:01"
    2) "May 30" (N.B. this is a minority of the articles)

    Now treats times as local timezone of the website instead of UTC.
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
        # For "May 30" format, we don't have time info,
        # so use current time in local timezone
        from dateutil import tz

        local_tz = tz.gettz(website_timezone)
        if local_tz is None:
            local_tz = UTC

        current_local = datetime.now(local_tz)
        date = datetime(
            2025,
            month_dict[date_i.split()[0]],
            int(date_i.split()[1]),
            current_local.hour,
            0,
            0,
            tzinfo=local_tz,
        ).astimezone(UTC)  # Convert to UTC for storage
        return date

    try:
        # For "30-05-2025 | 19:01" format, parse as local time
        parts = date_i.split("|")
        if len(parts) != 2:
            return datetime.now(UTC)

        date_part = parts[0].strip()
        time_part = parts[1].strip()

        # Parse date part (dd-mm-yyyy)
        date_components = date_part.split("-")
        if len(date_components) != 3:
            return datetime.now(UTC)

        day = int(date_components[0])
        month = int(date_components[1])
        year = int(date_components[2])

        # Parse time part (hh:mm)
        time_components = time_part.split(":")
        if len(time_components) != 2:
            return datetime.now(UTC)

        hour = int(time_components[0])
        minute = int(time_components[1])

        from dateutil import tz

        local_tz = tz.gettz(website_timezone)
        if local_tz is None:
            local_tz = UTC

        # Create datetime in local timezone
        local_date = datetime(
            year,
            month,
            day,
            hour,
            minute,
            0,
            tzinfo=local_tz,
        )

        # Convert to UTC for storage
        return local_date.astimezone(UTC)
    except Exception:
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
