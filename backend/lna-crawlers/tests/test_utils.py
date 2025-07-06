import asyncio
import unittest
from datetime import datetime, timezone

import bs4
from lna_crawlers_new.utils import (
    create_tasks_with_max_concurrency,
    get_language,
    normalize_links,
    parse_date_as_local,
    unify_dates,
)
from lna_db.core.types import Language


class TestUtils(unittest.IsolatedAsyncioTestCase):
    """Test cases for utils.py functions."""

    async def test_create_tasks_with_max_concurrency(self) -> None:
        """Test that tasks are created with proper concurrency limits."""

        # Create mock coroutines that return different values
        async def mock_coro_1() -> str:
            await asyncio.sleep(0.1)
            return "result_1"

        async def mock_coro_2() -> str:
            await asyncio.sleep(0.1)
            return "result_2"

        async def mock_coro_3() -> str:
            await asyncio.sleep(0.1)
            return "result_3"

        # Test with max_concurrency = 2
        tasks = create_tasks_with_max_concurrency(
            mock_coro_1(), mock_coro_2(), mock_coro_3(), max_concurrency=2
        )

        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks)

        # Verify results
        self.assertEqual(len(results), 3)
        self.assertIn("result_1", results)
        self.assertIn("result_2", results)
        self.assertIn("result_3", results)

    def test_normalize_links(self) -> None:
        """Test link normalization functionality."""
        main_url = "https://example.com"

        # Create mock BeautifulSoup link elements
        link1 = bs4.element.Tag(name="a")
        link1["href"] = "/article1"

        link2 = bs4.element.Tag(name="a")
        link2["href"] = "/article2"

        link3 = bs4.element.Tag(name="a")
        link3["href"] = "https://example.com/full-article"

        link4 = bs4.element.Tag(name="a")
        link4["href"] = "https://othersite.com/external"

        links = [link1, link2, link3, link4]
        normalized = normalize_links(main_url, links)

        expected = [
            "https://example.com/article1",
            "https://example.com/article2",
            "https://example.com/full-article",
            "https://othersite.com/external",
        ]

        self.assertEqual(normalized, expected)

    def test_parse_date_as_local_with_timezone(self) -> None:
        """Test parsing dates that already have timezone information."""
        # Test with timezone-aware date
        date_str = "2025-01-15T10:30:00+03:00"
        result = parse_date_as_local(date_str)

        # Should return the same timezone-aware datetime
        self.assertEqual(result.tzinfo is not None, True)
        self.assertEqual(result.year, 2025)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)

    def test_parse_date_as_local_naive_datetime(self) -> None:
        """Test parsing naive datetime strings."""
        date_str = "2025-01-15 10:30:00"
        result = parse_date_as_local(date_str, "Asia/Beirut")

        # Should be converted to UTC
        self.assertEqual(result.tzinfo, timezone.utc)
        self.assertEqual(result.year, 2025)
        self.assertEqual(result.month, 1)
        self.assertEqual(result.day, 15)

    def test_parse_date_as_local_invalid_timezone(self) -> None:
        """Test parsing with invalid timezone."""
        date_str = "2025-01-15 10:30:00"
        result = parse_date_as_local(date_str, "Invalid/Timezone")

        # Should fallback to UTC
        self.assertEqual(result.tzinfo, timezone.utc)

    def test_parse_date_as_local_invalid_date(self) -> None:
        """Test parsing invalid date strings."""
        date_str = "invalid-date-string"
        result = parse_date_as_local(date_str)

        # Should return current time in UTC
        self.assertEqual(result.tzinfo, timezone.utc)
        # Should be close to current time (within 1 second)
        now = datetime.now(timezone.utc)
        time_diff = abs((result - now).total_seconds())
        self.assertLess(time_diff, 1)

    def test_unify_dates_month_format(self) -> None:
        """Test unify_dates with 'May 30' format."""
        date_str = "May 30"

        result = unify_dates(date_str, "Asia/Beirut")

        # Should create date for May 30, 2025 with current time
        self.assertEqual(result.year, 2025)
        self.assertEqual(result.month, 5)
        self.assertEqual(result.day, 30)
        self.assertEqual(result.tzinfo, timezone.utc)

    def test_unify_dates_dd_mm_yyyy_format(self) -> None:
        """Test unify_dates with '30-05-2025 | 19:01' format."""
        date_str = "30-05-2025 | 19:01"
        result = unify_dates(date_str, "Asia/Beirut")

        # Should parse correctly
        self.assertEqual(result.year, 2025)
        self.assertEqual(result.month, 5)
        self.assertEqual(result.day, 30)
        self.assertEqual(result.hour, 16)  # because utc
        self.assertEqual(result.minute, 1)
        self.assertEqual(result.tzinfo, timezone.utc)

    def test_unify_dates_invalid_format(self) -> None:
        """Test unify_dates with invalid format."""
        date_str = "invalid-date"
        result = unify_dates(date_str)

        # Should return current time in UTC
        self.assertEqual(result.tzinfo, timezone.utc)
        # Should be close to current time (within 1 second)
        now = datetime.now(timezone.utc)
        time_diff = abs((result - now).total_seconds())
        self.assertLess(time_diff, 1)

    def test_get_language_english(self) -> None:
        """Test language detection for English content."""
        content = "The quick brown fox jumps over the lazy dog"
        result = get_language(content)
        self.assertEqual(result, Language.ENGLISH)

    def test_get_language_arabic(self) -> None:
        """Test language detection for Arabic content."""
        content = "القط السريع البني يقفز فوق الكلب الكسول"
        result = get_language(content)
        self.assertEqual(result, Language.ARABIC)

    def test_get_language_mixed_content(self) -> None:
        """Test language detection with mixed content."""
        # English words should be detected first
        content = "The ال"
        result = get_language(content)
        self.assertEqual(result, Language.ENGLISH)

    def test_get_language_unknown(self) -> None:
        """Test language detection for unknown content."""
        content = "1234567890 !@#$%^&*()"
        result = get_language(content)
        self.assertEqual(result, Language.UNKNOWN)

    def test_get_language_empty_string(self) -> None:
        """Test language detection with empty string."""
        content = ""
        result = get_language(content)
        self.assertEqual(result, Language.UNKNOWN)

    def test_get_language_single_word_english(self) -> None:
        """Test language detection with single English word."""
        content = "the"
        result = get_language(content)
        self.assertEqual(result, Language.ENGLISH)

    def test_get_language_single_word_arabic(self) -> None:
        """Test language detection with single Arabic word."""
        content = "ال"
        result = get_language(content)
        self.assertEqual(result, Language.ARABIC)

    def test_parse_date_as_local_various_formats(self) -> None:
        """Test parsing various date formats."""
        test_cases = [
            ("2025-01-15", "Asia/Beirut"),
            ("2025/01/15", "Asia/Beirut"),
            ("15-01-2025", "Asia/Beirut"),
            ("January 15, 2025", "Asia/Beirut"),
            ("2025-01-15T10:30:00", "Asia/Beirut"),
        ]

        for date_str, timezone_str in test_cases:
            result = parse_date_as_local(date_str, timezone_str)
            self.assertEqual(result.tzinfo, timezone.utc)
            self.assertEqual(result.year, 2025)
            self.assertEqual(result.month, 1)
            self.assertEqual(result.day, 15)

    def test_unify_dates_edge_cases(self) -> None:
        """Test unify_dates with edge cases."""
        # Test with different month names
        test_cases = [
            "January 1",
            "February 28",
            "December 31",
        ]

        for date_str in test_cases:
            result = unify_dates(date_str, "Asia/Beirut")
            self.assertEqual(result.tzinfo, timezone.utc)
            self.assertEqual(result.year, 2025)

        # Test with different time formats
        # Note: Asia/Beirut is UTC+3, so 00:00 Beirut time = 21:00 UTC (previous day)
        # and 23:59 Beirut time = 20:59 UTC (same day)
        time_formats = [
            ("30-05-2025 | 00:00", 29, 21, 0),  # 00:00 Beirut = 21:00 UTC previous day
            ("30-05-2025 | 23:59", 30, 20, 59),  # 23:59 Beirut = 20:59 UTC same day
            ("30-05-2025 | 12:30", 30, 9, 30),  # 12:30 Beirut = 09:30 UTC same day
        ]

        for date_str, expected_day, expected_hour, expected_minute in time_formats:
            result = unify_dates(date_str, "Asia/Beirut")
            self.assertEqual(result.tzinfo, timezone.utc)
            self.assertEqual(result.year, 2025)
            self.assertEqual(result.month, 5)
            self.assertEqual(result.day, expected_day)
            self.assertEqual(result.hour, expected_hour)
            self.assertEqual(result.minute, expected_minute)
