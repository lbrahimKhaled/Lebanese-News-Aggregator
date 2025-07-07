# news.py


from fastapi import APIRouter, FastAPI
from lna_db.models.news import AggregatedStory as DbAggregatedStory

from lna_app.latency_utils import timeit
from lna_app.schema.schema import (
    AggregatedClaimListResponse,
    AggregatedStoryCreate,
    ArticleCreate,
    ArticleListResponse,
    EnrichedStoryListResponse,
    FilterParams,
    SourceCreate,
    SourceListResponse,
    StoryFilterRequest,
    TimeBasedClusteringRequest,
    UserCreate,
    UserListResponse,
)
from lna_app.services.news_service import (
    cluster_articles_into_stories_by_date,
    create_aggregated_story,
    create_article,
    create_source,
    create_user,
    get_aggregated_claims,
    get_articles_paginated,
    get_enriched_stories,
    get_sources_paginated,
    get_users_paginated,
)

app = FastAPI()
router = APIRouter()


@router.post("/stories", response_model=EnrichedStoryListResponse)
async def get_stories(filter_req: StoryFilterRequest) -> EnrichedStoryListResponse:
    """
    Fetch enriched stories with optional source name filtering.

    - **start_time:** Return stories published after this timestamp.
    - **offset:** Skip this many filtered stories.
    - **page_size:** Return exactly this many filtered stories (after filtering).
    - **sources_filter** (`filter_req.sources_filter`): optional `StringFilter`
        controllingsource-based filtering:
        - `filtering_type` (`contains_any` / `contains_all` / `contains_none`)
        - `strings`: list of source UUIDs
      If `None` or empty, no source-based filtering is applied.
    - **labels_filter** (`filter_req.labels_filter`): optional `StringFilter`
        controlling label-based filtering in the same way.
    - **search_query** (`filter_req.search_query`): optional search term to look for in
        story title or summary.
    """
    result = await get_enriched_stories(
        cutoff_date=filter_req.cutoff_date,
        offset=filter_req.offset,
        page_size=filter_req.page_size,
        sources_filter=filter_req.sources_filter,
        labels_filter=filter_req.labels_filter,
        search_query=filter_req.search_query,
    )
    return EnrichedStoryListResponse(enriched_stories=result)


@router.get("/users", response_model=UserListResponse)
async def get_users() -> UserListResponse:
    """Fetch and return all users."""
    users = await get_users_paginated()
    return UserListResponse(users=users)


@router.get("/sources", response_model=SourceListResponse)
async def get_sources() -> SourceListResponse:
    """Fetch and return all sources."""
    sources = await get_sources_paginated()
    return SourceListResponse(sources=sources)


@router.post("/articles", response_model=ArticleListResponse)
async def get_articles(filter_req: FilterParams) -> ArticleListResponse:
    """Fetch and return articles with optional pagination,
    search, and source filtering."""
    articles = await get_articles_paginated(
        skip=filter_req.offset or 0,
        limit=filter_req.page_size or 10,
        search_query=filter_req.search_query,
        sources_filter=filter_req.sources_filter,
    )
    return ArticleListResponse(articles=articles)


@router.post("/sources")
async def create_source_endpoint(source_data: SourceCreate) -> None:
    """Create a new source."""
    await create_source(source_data)


@router.post("/users")
async def create_user_endpoint(user_data: UserCreate) -> None:
    """Create a new user."""
    await create_user(user_data)


@router.post("/articles")
async def create_article_endpoint(article_data: ArticleCreate) -> None:
    """Create a new article."""
    await create_article(article_data)


@router.post("/stories/create")
async def create_story_endpoint(story_data: AggregatedStoryCreate) -> None:
    """Create a new aggregated story."""
    await create_aggregated_story(story_data)


@router.post("/cluster_articles_by_time")
async def cluster_articles_by_time(
    time_based_clustering_request: TimeBasedClusteringRequest,
) -> None:
    """Group the articles of the last day and put them as a story"""
    await cluster_articles_into_stories_by_date(time_based_clustering_request)


@router.get("/labels", response_model=list[str])
@timeit
async def get_available_labels() -> list[str]:
    """
    Get all unique labels from stories.
    """
    # directly ask Mongo for all distinct entries in the "labels" array
    distinct_labels: list[
        str
    ] = await DbAggregatedStory.get_motor_collection().distinct("labels")
    return sorted(distinct_labels)


@router.post("/aggregated_claims", response_model=AggregatedClaimListResponse)
async def get_aggregated_claims_endpoint(
    filter_req: FilterParams,
) -> AggregatedClaimListResponse:
    """
    Fetch aggregated claims with optional source name filtering.

    - **cutoff_date:** Return claims published before this timestamp.
    - **offset:** Skip this many filtered claims.
    - **page_size:** Return exactly this many filtered claims (after filtering).
    - **sources_filter** (`filter_req.sources_filter`): optional `StringFilter`
        controlling source-based filtering:
        - `filtering_type` (`contains_any` / `contains_all` / `contains_none`)
        - `strings`: list of source UUIDs
      If `None` or empty, no source-based filtering is applied.
    - **search_query** (`filter_req.search_query`): optional search term to look for in
        claim text.
    """
    claims = await get_aggregated_claims(
        cutoff_date=filter_req.cutoff_date,
        offset=filter_req.offset,
        page_size=filter_req.page_size,
        sources_filter=filter_req.sources_filter,
        search_query=filter_req.search_query or "",
    )
    return AggregatedClaimListResponse(aggregated_claims=claims)


app.include_router(router)
