from datetime import datetime, timezone
from enum import Enum
from typing import Annotated, Any, Optional
from uuid import uuid4

from beanie import Indexed
from lna_db.core.types import DateTimeWithTZ, Language, UUIDstr
from pydantic import BaseModel, EmailStr, Field

# --- Existing Schemas ---


class UserPreferences(BaseModel):
    """
    Stores the user's preferences, such as which sources they follow
    and their preferred language.
    Attributes:
        source_ids: List of unique identifiers (UUIDs) of the sources a user follows.
        language: The preferred language in which the user wants to read news.
    """

    source_ids: list[UUIDstr] = Field(
        default_factory=list, description="List of Source IDs that the user follows."
    )
    language: Language = Field(
        default=Language.UNKNOWN, description="Preferred language for reading news."
    )


class User(BaseModel):
    """
    Represents a user in the system.
    Attributes:
        id: Unique identifier for the user.
        email: Email address used for contact and authentication.
        preferences: User preferences, including source subscriptions and language.
    """

    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the article (UUID)."
    )
    email: EmailStr = Field(..., description="User's email address.")
    username: Annotated[str, Indexed(unique=True)] = Field(
        ..., description="Username of the user"
    )
    full_name: str = Field(..., description="Full name of the user")
    preferences: UserPreferences = Field(default_factory=lambda: UserPreferences())


class Source(BaseModel):
    """
    Represents a source from which articles can be collected.
    Attributes:
        id: Unique identifier for the source (UUID).
        name: Display name of the source.
        urls: List of URLs associated with the source (e.g., homepage, RSS feed).
    """

    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the article (UUID)."
    )
    name: str = Field(
        ..., description="Display name of the source (e.g., 'Daily Star Lebanon')."
    )
    url: str = Field(
        ..., description="URL (homepage or RSS feed) associated with this source."
    )


class Article(BaseModel):
    """
    Represents a single article fetched from a given source.
    Attributes:
        id: Unique identifier for the article (UUID).
        source_id: ID referencing the Source from which this article was collected.
        url: Direct URL to the article.
        publish_date: Date and time when the article was published.
        title: Title of the article.
        content: Full body text of the article.
        language: Language of the article, defaults to UNKNOWN if undetermined.
    """

    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the article (UUID)."
    )
    source_id: UUIDstr = Field(
        ..., description="Reference to the Source.id this article belongs to."
    )
    url: str = Field(..., description="Direct URL to the published article.")
    publish_date: DateTimeWithTZ = Field(
        ..., description="Date and time when the article was published."
    )
    title: str = Field(..., description="Title of the article.")
    content: str = Field(..., description="Full body text of the article.")
    language: Language = Field(
        Language.UNKNOWN, description="Language of the article; defaults to UNKNOWN."
    )
    crawler: str = Field(..., description="crawler name which generated this article")
    image_url: str = Field(
        default="",
        description=(
            "Link associated with the article, extracted and set alongside "
            "the other fields of the article."
        ),
    )
    source_name: str = Field(
        default="Unknown Source",
        description="Name of the source from which this article was collected.",
    )
    source_url: str = Field(
        default="",
        description="URL of the source from which this article was collected.",
    )


class AggregatedStory(BaseModel):
    """
    Represents a clustered or aggregated news 'event' or 'story,'
    which groups multiple articles covering the same topic or event.
    Attributes:
        id: Unique identifier for the aggregated story (UUID).
        title: System-generated or AI-generated title describing the cluster.
        summary: A short summary of the story or event.
        language: Language of the aggregated story (usually the dominant language).
        publish_date: Representative date for the story (e.g.,
        earliest publish date among articles).
        article_ids: List of article IDs (UUIDs) that belong to this aggregated story.
        aggregator: The aggregator which lead to this aggregated story.
        aggregation_key: The key of the aggregation, for time based it will be the hour,
        for topic based it will be the topic.
    """

    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the article (UUID)."
    )
    title: str = Field(..., description="Descriptive title for the aggregated story.")
    summary: str = Field(
        ..., description="Short overview or summary of the aggregated story."
    )
    language: Language = Field(..., description="Language of the aggregated story.")
    publish_date: DateTimeWithTZ = Field(
        ..., description="Representative publish date (e.g., earliest article date)."
    )
    article_ids: list[UUIDstr] = Field(
        ..., description="List of UUIDs referencing articles in this story cluster."
    )
    aggregator: str = Field(
        ..., description="The aggregator which lead to this aggregated story"
    )
    aggregation_key: str = Field(
        ...,
        description="The key of the aggregation, for time based it will be the hour, "
        "for topic based it will be the topic",
    )


class AggregatedStoryListResponse(BaseModel):
    stories: list[AggregatedStory] = Field(
        ..., description="List of aggregated stories."
    )


class UserListResponse(BaseModel):
    users: list[User] = Field(..., description="List of users.")


class SourceListResponse(BaseModel):
    sources: list[Source] = Field(..., description="List of news sources.")


class ArticleListResponse(BaseModel):
    articles: list[Article] = Field(..., description="List of articles.")


class UserCreate(BaseModel):
    google_id: str
    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the user (UUID)."
    )
    email: EmailStr
    username: str
    full_name: str
    preferences: dict[str, Any] = {}


class SourceCreate(BaseModel):
    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the source (UUID)."
    )
    name: str
    url: str


class ArticleCreate(BaseModel):
    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the article (UUID)."
    )
    source_id: UUIDstr
    url: str
    publish_date: DateTimeWithTZ
    title: str
    content: str
    language: str
    crawler: str
    image_url: str = Field(
        default="",
        description=(
            "Link associated with the article, extracted and set alongside "
            "the other fields of the article."
        ),
    )


class AggregatedStoryCreate(BaseModel):
    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique identifier for the story (UUID)."
    )
    title: str
    summary: str
    language: str
    publish_date: DateTimeWithTZ
    article_ids: list[UUIDstr]
    aggregator: str = Field(
        ..., description="The aggregator which lead to this aggregated story"
    )
    aggregation_key: str = Field(
        ...,
        description="The key of the aggregation, for time based it will be the hour,"
        "for topic based it will be the topic",
    )
    labels: list[str] = Field(
        default_factory=list, description="List of labels associated with the story."
    )


class TimeBasedClusteringRequest(BaseModel):
    """
    Schema for time-based clustering request parameters.

    Attributes:
        start_time: The starting datetime to begin clustering from.
        end_time: The ending datetime after which clustering should stop.
        duration: Time window size in hours to group articles together.
    """

    start_time: DateTimeWithTZ = Field(
        ..., description="Start time in ISO format (e.g., 2023-10-01T12:00:00)"
    )
    end_time: DateTimeWithTZ = Field(
        ..., description="End time in ISO format (e.g., 2023-10-01T18:00:00)"
    )
    duration: int = Field(
        ...,
        gt=0,
        description="Clustering duration in hours (e.g., 6 means 6-hour windows)",
    )


# --- New FilteringType and StringFilter ---
class FilteringType(str, Enum):
    CONTAINS_ANY = "contains_any"
    CONTAINS_NONE = "contains_none"
    CONTAINS_ALL = "contains_all"


class StringFilter(BaseModel):
    filtering_type: FilteringType
    strings: list[str]


# --- Updated Request Model for Stories Filtering ---
class StoryFilterRequest(BaseModel):
    """Request model for filtering stories with various criteria."""

    cutoff_date: DateTimeWithTZ = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description=(
            "Cutoff date. The API will return stories with publish date earlier "
            "than this date."
        ),
    )
    offset: int = Field(default=0, description="Offset for pagination.")
    page_size: int = Field(default=10, description="Page size for pagination.")
    sources_filter: Optional[StringFilter] = Field(
        None, description="Filter for source names using the StringFilter model."
    )
    labels_filter: Optional[StringFilter] = Field(
        None, description="Filter for story labels using the StringFilter model."
    )
    search_query: Optional[str] = Field(
        default="", description="Search term to look for in story title or summary."
    )


# --- New Enriched Response Models ---


class EnrichedArticle(BaseModel):
    """Represents article info for a story, including the source details."""

    id: UUIDstr
    url: str
    source_name: str
    source_url: Optional[str] = None
    publish_date: DateTimeWithTZ
    title: str


class EnrichedStory(BaseModel):
    """Represents a story with its enriched article data."""

    id: UUIDstr
    title: str
    summary: str
    language: str
    publish_date: DateTimeWithTZ
    articles: list[EnrichedArticle]
    image_url: Optional[str] = None
    labels: list[str]
    source_ids: list[UUIDstr]


class EnrichedStoryListResponse(BaseModel):
    """
    Top-level response model to encapsulate the enriched stories list.
    """

    enriched_stories: list[EnrichedStory]


class AggregatedClaim(BaseModel):
    """Model representing an aggregated claim about an event."""

    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique aggregated claim identifier."
    )

    text: str = Field(..., description="The claim text itself.")

    article_ids: list[UUIDstr] = Field(
        ...,
        description="List of IDs of the articles from which the source claims were generated.",  # noqa: E501
    )

    claim_ids: list[UUIDstr] = Field(
        ...,
        description="List of IDs of the claims from which the aggregated claim was generated.",  # noqa: E501
    )

    image_url: str = Field(
        default="",
        description=(
            "Link associated with the aggregated claim, extratced and set alongside "
            "the other fields of the aggregated claim."
        ),
    )
    source_ids: list[UUIDstr] = Field(default_factory=list)

    aggregator: str = Field(..., description="The aggregator which lead to this claim")

    class Config:
        arbitrary_types_allowed = True

    class Settings:
        name = "aggregated_claims"


class EnrichedAggregatedClaim(BaseModel):
    """Model representing an enriched aggregated claim with article details."""

    uuid: UUIDstr = Field(
        default_factory=uuid4, description="Unique aggregated claim identifier."
    )

    text: str = Field(..., description="The claim text itself.")

    article_ids: list[UUIDstr] = Field(
        ...,
        description=(
            "List of IDs of the articles from which the source claims were generated."
        ),
    )

    claim_ids: list[UUIDstr] = Field(
        ...,
        description=(
            "List of IDs of the claims from which the aggregated claim was generated."
        ),
    )

    image_url: str = Field(
        default="",
        description=(
            "Link associated with the aggregated claim, extratced and set alongside "
            "the other fields of the aggregated claim."
        ),
    )
    source_ids: list[UUIDstr] = Field(default_factory=list)

    aggregator: str = Field(..., description="The aggregator which lead to this claim")

    created_at: DateTimeWithTZ = Field(
        ..., description="Timestamp when the claim was created"
    )

    articles: list[EnrichedArticle] = Field(
        ...,
        description="List of enriched articles with their URLs and publish dates.",
    )

    class Config:
        arbitrary_types_allowed = True


class AggregatedClaimListResponse(BaseModel):
    """Response model for a list of aggregated claims."""

    aggregated_claims: list[EnrichedAggregatedClaim] = Field(
        ..., description="List of enriched aggregated claims."
    )


class AggregatedClaimFilterRequest(BaseModel):
    """Request model for filtering aggregated claims."""

    cutoff_date: DateTimeWithTZ = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description=(
            "Cutoff date. The API will return claims with publish date earlier "
            "than this date."
        ),
    )

    offset: int = Field(default=0, description="Offset for pagination")
    page_size: int = Field(default=10, description="Page size for pagination")

    sources_filter: Optional[StringFilter] = Field(
        None, description="Filter for source names using the StringFilter model"
    )

    search_query: Optional[str] = Field(
        default="",
        description="Search term to look for in claim text",
    )
