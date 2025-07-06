"""Core types and enums used across the application."""

from datetime import datetime
from enum import Enum
from typing import Annotated
from uuid import UUID

from pydantic import PlainSerializer


class Language(str, Enum):
    """Language options for content."""

    ENGLISH = "en"
    ARABIC = "ar"
    UNKNOWN = "unknown"


# Custom type that maintains UUID type safety internally but serializes to string
# in API responses. This ensures consistent UUID handling across the application
# while providing clean string-based UUIDs in JSON responses and MongoDB storage.
UUIDstr = Annotated[UUID, PlainSerializer(lambda x: str(x), return_type=str)]


def serialize_datetime_with_timezone(dt: datetime) -> str:
    """Serialize datetime to ISO format with timezone information."""
    if dt.tzinfo is None:
        # If no timezone info, assume UTC
        from datetime import timezone

        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


# Custom type that maintains datetime type safety internally but serializes
# to ISO string with timezone information in API responses.
DateTimeWithTZ = Annotated[
    datetime, PlainSerializer(serialize_datetime_with_timezone, return_type=str)
]
