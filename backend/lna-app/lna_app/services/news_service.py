# services/news_service.py
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

from beanie import SortDirection
from beanie.operators import And
from lna_db.core.types import Language, UUIDstr
from lna_db.models.news import (
    AggregatedClaim,
    AggregatedStory,
    UserPreferences,
)
from lna_db.models.news import (
    AggregatedStory as DbAggregatedStory,
)
from lna_db.models.news import (
    Article as DbArticle,
)
from lna_db.models.news import (
    Source as DbSource,
)
from lna_db.models.news import (
    User as DbUser,
)

from lna_app.latency_utils import timeit
from lna_app.schema.schema import (
    AggregatedStoryCreate,
    Article,
    ArticleCreate,
    EnrichedAggregatedClaim,
    EnrichedArticle,
    EnrichedStory,
    FilteringType,
    Source,
    SourceCreate,
    StringFilter,
    TimeBasedClusteringRequest,
    User,
    UserCreate,
)
from lna_app.services.clustering import generate_summary


async def get_stories_paginated(
    skip: int = 0, limit: int = 10
) -> list[AggregatedStory]:
    db_stories = await DbAggregatedStory.find().skip(skip).limit(limit).to_list()
    return [AggregatedStory(**story.model_dump()) for story in db_stories]


async def get_users_paginated(skip: int = 0, limit: int = 10) -> list[User]:
    db_users = await DbUser.find().skip(skip).limit(limit).to_list()
    return [User(**user.model_dump()) for user in db_users]


async def get_sources_paginated(skip: int = 0, limit: int = 10) -> list[Source]:
    db_sources = await DbSource.find().skip(skip).limit(limit).to_list()
    return [Source(**source.model_dump()) for source in db_sources]


async def get_articles_paginated(
    skip: int = 0,
    limit: int = 10,
    search_query: Optional[str] = None,
    sources_filter: Optional[StringFilter] = None,
) -> list[Article]:
    query: dict[str, Any] = {}

    # Exclude articles with crawler = "LNACrawlerTimer"
    query["crawler"] = {"$ne": "LNACrawlerTimer"}

    # Add source filter if provided
    if sources_filter and sources_filter.strings:
        try:
            source_uuids = [UUID(s) for s in sources_filter.strings]
            match sources_filter.filtering_type:
                case FilteringType.CONTAINS_ANY:
                    query["source_id"] = {"$in": source_uuids}
                case FilteringType.CONTAINS_ALL:
                    # For articles, CONTAINS_ALL doesn't make sense since each article
                    # has only one source So we treat it the same as CONTAINS_ANY
                    query["source_id"] = {"$in": source_uuids}
                case FilteringType.CONTAINS_NONE:
                    query["source_id"] = {"$nin": source_uuids}
        except ValueError as e:
            raise ValueError(f"Invalid UUID in sources_filter: {e}")

    if search_query:
        keywords = search_query.lower().split()
        query["$and"] = [
            {
                "$or": [
                    {"title": {"$regex": keyword, "$options": "i"}},
                    {"content": {"$regex": keyword, "$options": "i"}},
                ]
            }
            for keyword in keywords
        ]

    db_articles = (
        await DbArticle.find(query)
        .sort([("publish_date", SortDirection.DESCENDING)])
        .skip(skip)
        .limit(limit)
        .to_list()
    )

    # Get all source IDs from the articles
    source_ids = list(set(article.source_id for article in db_articles))

    # Fetch all sources
    sources = await DbSource.find({"uuid": {"$in": source_ids}}).to_list()
    source_map = {source.uuid: source for source in sources}

    # Create enriched articles with source information
    enriched_articles = []
    for article in db_articles:
        source = source_map.get(article.source_id)
        if source is not None:
            source_name = source.name
            source_url = source.url
        else:
            source_name = "Unknown Source"
            source_url = ""
        enriched_article = Article(
            uuid=article.uuid,
            source_id=article.source_id,
            url=article.url,
            publish_date=article.publish_date,
            title=article.title,
            content=article.content,
            language=article.language,
            crawler=article.crawler,
            image_url=article.image_url,
            source_name=source_name,
            source_url=source_url,
        )
        enriched_articles.append(enriched_article)

    return enriched_articles


async def create_user(user_data: UserCreate) -> None:
    preference = UserPreferences(**user_data.preferences)
    db_user = DbUser(
        google_id=user_data.google_id,
        uuid=user_data.uuid,
        email=user_data.email,
        username=user_data.username,
        full_name=user_data.full_name,
        preferences=preference,
    )
    await db_user.insert()


async def create_source(source_data: SourceCreate) -> None:
    db_source = DbSource(
        uuid=source_data.uuid,
        url=source_data.url,
        name=source_data.name,
    )
    await db_source.insert()


async def create_article(article_data: ArticleCreate) -> None:
    try:
        language = Language(article_data.language)
        article = DbArticle(
            uuid=article_data.uuid,
            source_id=article_data.source_id,
            url=article_data.url,
            publish_date=article_data.publish_date,
            title=article_data.title,
            content=article_data.content,
            language=language,
            crawler=article_data.crawler,
            image_url=article_data.image_url,
        )
        await article.insert()
    except Exception as e:
        raise ValueError(f"Failed to create article: {str(e)}")


async def create_aggregated_story(story_data: AggregatedStoryCreate) -> None:
    language = Language(story_data.language)
    db_story = DbAggregatedStory(
        uuid=story_data.uuid,
        title=story_data.title,
        summary=story_data.summary,
        language=language,
        publish_date=story_data.publish_date,
        article_ids=story_data.article_ids,
        aggregation_key="",
        aggregator=story_data.aggregator,
        labels=story_data.labels,
    )
    await db_story.insert()


def build_string_filter(
    field: str,
    string_filter: Optional[StringFilter],
) -> dict[str, Any]:
    if not string_filter or not string_filter.strings:
        return {}

    raw = string_filter.strings

    if field == "source_ids":
        try:
            values = [UUID(s) for s in raw]
        except ValueError as e:
            raise ValueError(f"Invalid UUID in filter.{field}: {e}")
    else:
        values = raw

    match string_filter.filtering_type:
        case FilteringType.CONTAINS_ANY:
            return {field: {"$in": values}}
        case FilteringType.CONTAINS_ALL:
            return {field: {"$all": values}}
        case FilteringType.CONTAINS_NONE:
            return {field: {"$nin": values}}
        case _:
            return {}


@timeit
async def get_enriched_stories(
    cutoff_date: datetime,
    offset: int = 0,
    page_size: int = 10,
    sources_filter: Optional[StringFilter] = None,
    labels_filter: Optional[StringFilter] = None,
    search_query: Optional[str] = "",
) -> list[EnrichedStory]:
    """
    returns paginated stories sorted by most recent with:
      1. story.publish_date < cutoff_date
      2. if source_ids is provided, story.article_ids must contain at least one article
         whose Article.source_id is in source_ids
      3. Filters stories based on labels, while maintaining preference on the behavior
         of the label_filter_type and label_match_type.
    """
    query: dict[str, Any] = {"publish_date": {"$lt": cutoff_date}}

    # Add source_ids filter if provided
    query.update(build_string_filter("source_ids", sources_filter))
    # Add labels filter if provided
    query.update(build_string_filter("labels", labels_filter))

    keywords = []
    if search_query:
        keywords = search_query.lower().split()

    if search_query:
        # Search in title or summary fields, case-insensitive regex
        query["$and"] = [
            {
                "$or": [
                    {"title": {"$regex": keyword, "$options": "i"}},
                    {"summary": {"$regex": keyword, "$options": "i"}},
                ]
            }
            for keyword in keywords
        ]

    matching_stories = (
        await DbAggregatedStory.find(query)
        .sort(
            [
                ("publish_date", SortDirection.DESCENDING),
                ("_id", SortDirection.DESCENDING),
            ]
        )
        .skip(offset)
        .limit(page_size)
        .to_list()
    )

    # get all matching articles
    matching_article_ids: list[UUIDstr] = []
    for story in matching_stories:
        matching_article_ids.extend(story.article_ids)
    matching_article_ids = list(set(matching_article_ids))
    matching_articles = await DbArticle.find(
        {"uuid": {"$in": matching_article_ids}}
    ).to_list()
    article_id_to_article: dict[UUIDstr, DbArticle] = {
        article.uuid: article for article in matching_articles
    }

    # get all matching sources
    matching_source_ids = []
    for story in matching_stories:
        matching_source_ids.extend(story.source_ids)
    matching_source_ids = list(set(matching_source_ids))
    matching_sources = await DbSource.find(
        {"uuid": {"$in": matching_source_ids}}
    ).to_list()
    source_id_to_source: dict[UUIDstr, Source] = {
        src.uuid: Source(uuid=src.uuid, name=src.name, url=src.url)
        for src in matching_sources
    }

    # enrich the stories
    enriched_stories: list[EnrichedStory] = []
    for story in matching_stories:
        articles = [article_id_to_article[uuid] for uuid in story.article_ids]
        enriched_articles = []
        for article in articles:
            if article.source_id in source_id_to_source:
                source = source_id_to_source[article.source_id]
                if source is not None:
                    source_name = source.name
                    source_url = source.url
                else:
                    source_name = "Unknown Source"
                    source_url = ""

                enriched_articles.append(
                    EnrichedArticle(
                        id=article.uuid,
                        url=article.url,
                        source_name=source_name,
                        source_url=source_url,
                        publish_date=article.publish_date,
                        title=article.title,
                    )
                )
        enriched_stories.append(
            EnrichedStory(
                id=story.uuid,
                title=story.title,
                summary=story.summary,
                language=story.language,
                publish_date=story.publish_date,
                articles=enriched_articles,
                labels=story.labels,
                source_ids=story.source_ids,
                image_url=story.image_url,
            )
        )

    return enriched_stories


async def cluster_articles_into_stories_by_date(
    time_based_clustering_request: TimeBasedClusteringRequest,
) -> None:
    range_begin = time_based_clustering_request.start_time.astimezone(timezone.utc)
    end_time = time_based_clustering_request.end_time.astimezone(timezone.utc)
    if range_begin >= end_time:
        raise ValueError(f"Invalid time range provided. {range_begin=} >= {end_time=}")
    if range_begin > datetime.now(timezone.utc):
        raise ValueError(
            f"Invalid time range provided. {range_begin=} > "
            f"{datetime.now(timezone.utc)=}"
        )
    duration = int(time_based_clustering_request.duration)
    while range_begin < end_time:
        range_end = min(range_begin + timedelta(hours=duration), end_time)

        # Query articles within the specified time range
        db_articles = await DbArticle.find(
            And(
                DbArticle.publish_date > range_begin,
                DbArticle.publish_date < range_end,
                DbArticle.crawler != "LNACrawlerTimer",
            )
        ).to_list()

        if not db_articles:
            continue

        summary_generated = generate_summary(db_articles)
        ids = [article.uuid for article in db_articles]

        story = AggregatedStoryCreate(
            uuid=db_articles[0].uuid,
            title=f"News from {range_begin} to {range_end}",
            summary=summary_generated,
            language=db_articles[0].language,
            publish_date=datetime.now(),
            article_ids=ids,
            aggregator="Api_time_based_aggregator",
            aggregation_key=(
                f"News from {range_begin.isoformat()}, to {range_end.isoformat()}"
            ),
        )
        range_begin += timedelta(hours=duration)
        await create_aggregated_story(story)


async def get_aggregated_claims(
    cutoff_date: datetime,
    offset: int = 0,
    page_size: int = 10,
    sources_filter: Optional[StringFilter] = None,
    search_query: str = "",
) -> list[EnrichedAggregatedClaim]:
    """
    Get aggregated claims with optional filtering.

    Args:
        cutoff_date: Return claims published before this timestamp
        offset: Skip this many filtered claims
        page_size: Return exactly this many filtered claims
        sources_filter: Optional filter for source names
        search_query: Optional search term to look for in claim text

    Returns:
        List of enriched aggregated claims matching the filters
    """
    # Start with base query
    query = AggregatedClaim.find(AggregatedClaim.created_at <= cutoff_date)

    # Apply source filtering if provided
    if sources_filter and sources_filter.strings:
        if sources_filter.filtering_type == "contains_any":
            query = query.find({"source_ids": {"$in": sources_filter.strings}})
        elif sources_filter.filtering_type == "contains_all":
            # For contains_all, we need to ensure all source_ids are present
            for source_id in sources_filter.strings:
                query = query.find({"source_ids": source_id})
        elif sources_filter.filtering_type == "contains_none":
            query = query.find({"source_ids": {"$nin": sources_filter.strings}})

    # Apply text search if provided
    if search_query:
        query = query.find({"text": {"$regex": search_query, "$options": "i"}})

    # Sort by created_at in descending order to get latest claims first
    query = query.sort([("created_at", SortDirection.DESCENDING)])

    # Apply pagination
    query = query.skip(offset).limit(page_size)

    # Execute query and get claims
    db_claims = await query.to_list()

    # Get all article IDs from the claims
    article_ids = []
    for claim in db_claims:
        article_ids.extend(claim.article_ids)
    article_ids = list(set(article_ids))

    # Fetch all articles
    articles = await DbArticle.find({"uuid": {"$in": article_ids}}).to_list()
    article_map = {article.uuid: article for article in articles}

    # Get all source IDs from the articles
    source_ids = list(set(article.source_id for article in articles))

    # Fetch all sources
    sources = await DbSource.find({"uuid": {"$in": source_ids}}).to_list()
    source_map = {source.uuid: source for source in sources}

    # Create enriched claims
    enriched_claims = []
    for claim in db_claims:
        enriched_articles = []
        for article_id in claim.article_ids:
            if article_id in article_map:
                article = article_map[article_id]
                source = source_map.get(article.source_id)
                if source is not None:
                    source_name = source.name
                    source_url = source.url
                else:
                    source_name = "Unknown Source"
                    source_url = ""
                enriched_articles.append(
                    EnrichedArticle(
                        id=article.uuid,
                        url=article.url,
                        source_name=source_name,
                        source_url=source_url,
                        publish_date=article.publish_date,
                        title=article.title,
                    )
                )

        enriched_claims.append(
            EnrichedAggregatedClaim(
                **claim.model_dump(),
                articles=enriched_articles,
            )
        )

    return enriched_claims
