import logging
from datetime import datetime, timedelta

from beanie.operators import In
from lna_db.db.mongo import init_database
from lna_db.models.news import Article, Claim

from lna_aggregators.aggregator import AbstractAggregator
from lna_aggregators.summarizer import Summarizer


class TimeBasedClaimsAggregator(AbstractAggregator):
    """
    will aggregate claims into aggregated claims.
    """

    def __init__(
        self, database_username: str, database_password: str, mongo_uri_part2: str
    ) -> None:
        self.aggregator: str = TimeBasedClaimsAggregator.__name__
        self.database_username: str = database_username
        self.database_password: str = database_password
        self.mongo_uri_part2: str = mongo_uri_part2

    async def aggregate_claims(self, start_time: datetime, end_time: datetime) -> None:
        try:
            # prepare db
            await init_database(
                username=self.database_username,
                password=self.database_password,
                mongo_uri_part2=self.mongo_uri_part2,
            )

            logging.info(
                f"started aggregating claims between {start_time} and {end_time}"
            )

            claims_in_range = await Claim.find(
                Claim.created_at >= start_time,
                Claim.created_at <= end_time,
                Claim.aggregated_claim_id == None,  # noqa: E711
            ).to_list()

            id_to_claim = {str(claim.uuid): claim for claim in claims_in_range}

            logging.info(
                f"found {len(claims_in_range)} claims. {start_time=}, {end_time=}"
            )

            # Get all articles referenced by these claims
            article_ids = list(set(claim.article_id for claim in claims_in_range))
            articles = await Article.find(In(Article.uuid, article_ids)).to_list()
            article_id_to_article = {str(article.uuid): article for article in articles}

            summarizer = Summarizer()
            article_id_to_claims: dict[str, list[Claim]] = {}
            for claim in claims_in_range:
                article_id_str = str(claim.article_id)
                if article_id_str not in article_id_to_claims:
                    article_id_to_claims[article_id_str] = [claim]
                else:
                    article_id_to_claims[article_id_str].append(claim)

            batches: list[list[Claim]] = [[]]
            for k, grp in article_id_to_claims.items():
                if len(batches[-1]) + len(grp) < 50:
                    batches[-1].extend(grp)
                else:
                    batches.append(grp)

            for batch in batches:
                aggregated_claims = await summarizer.generate_aggregated_claims(batch)

                logging.info(
                    f"generated {len(aggregated_claims)} aggregated claims for batch of size {len(batch)}. {start_time=}, {end_time=}"  # noqa: E501
                )

                for agg_claim in aggregated_claims:
                    # Set aggregator name
                    agg_claim.aggregator = self.aggregator

                    # Set source_ids from the articles
                    agg_claim.source_ids = list(
                        set(
                            article_id_to_article[str(claim.article_id)].source_id
                            for claim in batch
                            if str(claim.article_id) in article_id_to_article
                        )
                    )

                    # Set image_url from the first article that has one
                    for claim in batch:
                        article_id_str = str(claim.article_id)
                        if article_id_str in article_id_to_article:
                            article = article_id_to_article[article_id_str]
                            if article.image_url:
                                agg_claim.image_url = article.image_url
                                break

                    # save new aggregated claims
                    await agg_claim.save()
                    for claim_id in agg_claim.claim_ids:
                        claim_id_str = str(claim_id)
                        if claim_id_str in id_to_claim:
                            id_to_claim[
                                claim_id_str
                            ].aggregated_claim_id = agg_claim.uuid
                            # update already aggregated claims so that we don't process them again  # noqa: E501
                            await id_to_claim[claim_id_str].save()
        except Exception:
            logging.exception("failed to aggregate claims")

    def _get_aggregation_key(self, time: datetime) -> str:
        return self._get_aggregation_key_and_next_hour(time)[0]

    def _get_aggregation_key_and_next_hour(
        self, time: datetime
    ) -> tuple[str, datetime]:
        current_hour = time.replace(minute=0, second=0, microsecond=0)
        next_hour = current_hour + timedelta(hours=1)
        return (f"{current_hour}_{next_hour}", next_hour)
