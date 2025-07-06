import unittest

from fastapi.testclient import TestClient
from lna_app.main import app
from lna_db.db.mock_db import init_mock_db
from lna_db.models.news import AggregatedStory


class TestNewsAPI(unittest.IsolatedAsyncioTestCase):
    """Test the FastAPI news API using get_mock_db()."""

    async def asyncSetUp(self) -> None:
        """Override FastAPI's get_database() dependency before each test."""
        # Initialize the mock database
        await init_mock_db()
        self.client = TestClient(app)

    async def asyncTearDown(self) -> None:
        """Reset FastAPI dependencies after each test."""
        app.dependency_overrides.clear()

    def test_get_stories(self) -> None:
        """Test fetching stories from the API using get_mock_db()."""
        # Use POST method with empty filter request
        response = self.client.post(
            "api/news/stories",
            json={"cutoff_date": "2024-12-31T23:59:59Z", "offset": 0, "page_size": 10},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIn("enriched_stories", data)
        self.assertIsInstance(data["enriched_stories"], list)
        self.assertGreater(len(data["enriched_stories"]), 0)

    async def test_get_stories_empty(self) -> None:
        """Test when the database returns no stories."""
        await AggregatedStory.delete_all()
        response = self.client.post(
            "api/news/stories",
            json={"cutoff_date": "2024-12-31T23:59:59Z", "offset": 0, "page_size": 10},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()

        self.assertIn("enriched_stories", data)
        self.assertEqual(len(data["enriched_stories"]), 0)
