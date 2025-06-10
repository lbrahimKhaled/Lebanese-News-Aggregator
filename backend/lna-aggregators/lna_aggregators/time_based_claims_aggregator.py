import logging
from datetime import datetime, timedelta

from lna_db.db.mongo import init_database
from lna_db.models.news import Claim

from lna_aggregators.aggregator import AbstractAggregator
from lna_aggregators.summarizer import Summarizer


class TimeBasedClaimsAggregator(AbstractAggregator):
    """
    will aggregate claims into aggregated claims.
    """

    def __init__(
        self, database_username: str, database_password: str, mongo_uri_part2: str
    ) -> None:
        self.aggregator = TimeBasedClaimsAggregator.__name__
        self.database_username = database_username
        self.database_password = database_password
        self.mongo_uri_part2 = mongo_uri_part2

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

            id_to_claim = {claim.uuid: claim for claim in claims_in_range}

            logging.info(
                f"found {len(claims_in_range)} claims. {start_time=}, {end_time=}"
            )

            summarizer = Summarizer()
            article_id_to_claims: dict[str, list[Claim]] = {}
            for claim in claims_in_range:
                if claim.uuid not in article_id_to_claims:
                    article_id_to_claims[claim.uuid] = [claim]
                else:
                    article_id_to_claims[claim.uuid].append(claim)

            batches = [[]]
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
                    # save new aggregated claims
                    await agg_claim.save()
                    for claim_id in agg_claim.claim_ids:
                        id_to_claim[claim_id].aggregated_claim_id = agg_claim.uuid
                        # update already aggregated claims so that we don't process them again  # noqa: E501
                        await id_to_claim[claim_id].save()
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
