import asyncio
import json
import logging
import os
from typing import Optional

from dotenv import load_dotenv
from google import genai
from google.api_core import exceptions
from google.genai import types
from google.genai.client import AsyncClient
from lna_db.models.news import AggregatedClaim, Article, Claim


class Summarizer:
    def __init__(self, gemeni_client: AsyncClient | None = None) -> None:
        if gemeni_client is None:
            load_dotenv()
            gemeni_key = str(os.environ.get("gemeni_key"))
            gemeni_client = genai.Client(api_key=gemeni_key).aio
        self.gemeni_client: AsyncClient = gemeni_client
        self.max_retries = 5
        self.initial_delay = 2  # seconds
        self.max_delay = 64  # seconds

    async def _make_api_call_with_retry(
        self,
        model: str,
        contents: list[str],
        config: types.GenerateContentConfig,
        operation_name: str,
    ) -> str:
        """Make an API call with exponential backoff retry logic."""
        delay = self.initial_delay
        last_exception: Optional[Exception] = None

        for attempt in range(self.max_retries):
            try:
                # Convert list of strings to proper Content objects
                content_objects = [
                    types.Content(parts=[types.Part(text=content)])
                    for content in contents
                ]

                response = await self.gemeni_client.models.generate_content(
                    model=model,
                    contents=content_objects,  # type: ignore
                    config=config,
                )
                return response.text or ""

            except exceptions.ResourceExhausted as e:
                last_exception = e
                if attempt < self.max_retries - 1:
                    # Get retry delay from error details if available
                    retry_delay = None
                    for detail in e.details:
                        if hasattr(detail, "retry_delay"):
                            retry_delay = int(detail.retry_delay.total_seconds())
                            break

                    # Use provided retry delay or calculate exponential backoff
                    wait_time = (
                        retry_delay if retry_delay else min(delay, self.max_delay)
                    )
                    logging.warning(
                        f"Rate limit hit for {operation_name}. "
                        f"Retrying in {wait_time} seconds (attempt "
                        + f"{attempt + 1}/{self.max_retries})"
                    )
                    await asyncio.sleep(wait_time)
                    delay *= 2  # Exponential backoff
                continue

            except Exception as e:
                last_exception = e
                if attempt < self.max_retries - 1:
                    wait_time = min(delay, self.max_delay)
                    logging.warning(
                        f"Error in {operation_name}. "
                        f"Retrying in {wait_time} seconds (attempt {attempt + 1}"
                        + f"/{self.max_retries}): {str(e)}"
                    )
                    await asyncio.sleep(wait_time)
                    delay *= 2
                continue

        # If we've exhausted all retries, raise the last exception
        raise last_exception or Exception(
            f"Failed to complete {operation_name} after {self.max_retries} attempts"
        )

    async def generate_summary(
        self,
        previous_summary: str,
        new_articles_content: str,
        output_language: str = "arabic",
    ) -> str:
        config = types.GenerateContentConfig(
            max_output_tokens=1000,
            temperature=0.1,
        )

        system_instruction = f"""
        You are an assistant responsible of aggregating news happening in Lebanon.
        Your task is to generate a summary for what happened during a certain period.
        You will be given the current summary (if any) which was generated from other
        articles corresponding to the same period, and you will be given the content
        of the new articles. Please generate a summary which would describe what
        happened in this period. The summary should capture all the important points.
        You summary needs to be in the following language: {output_language}.
        """

        contents = [
            f"""[system instruction]
        {system_instruction}
        [current summary]
        {previous_summary}
        [content of new articles]
        {new_articles_content}
                        """
        ]

        response_text = await self._make_api_call_with_retry(
            model="gemini-2.0-flash",
            contents=contents,
            config=config,
            operation_name="generate_summary",
        )

        logging.info(
            f"generated a summary of length {len(response_text)} for previous summary"
            + f" of length {len(previous_summary)} and new article contents of length"
            + f" {len(new_articles_content)}"
        )

        return response_text

    async def generate_claims(
        self,
        article: Article,
        output_language: str = "arabic",
    ) -> list[Claim]:
        config = types.GenerateContentConfig(
            max_output_tokens=1000,
            temperature=0.1,
        )

        system_instruction = f"""
        You are an assistant responsible of aggregating news happening in Lebanon.
        Your task is to generate claims as bullet points in a python list for what happened in a given article.
        You will be given the current article content. Please generate anywhere from 1 to 3 claims which would best describe what
        happened in this article. Each claim should capture an important point or event.
        All related events or claims (cause, effect, problem, solution...) have to be considered as one event (thus mentioned in one claim).
        For the above condition, make sure that the claims generated are not related, if they are, merge them into one event.
        Merge closely related points into one claim.
        Avoid repetition or minor details.
        Avoid repeating the same event with slightly different wording.
        Claims should be concise and not include minor details.
        The claims have to be brief, each claim should be a short sentence.
        All important points or events have to be covered by said claims.
        Your claims needs to be in the following language: {output_language}.
        Do not include any text apart from the list.
        Do not add any formatting or text before or after the list.
        Do not wrap the output in triple backticks (```), or apply any syntax highlighting or markdown formatting.
        Your response must start with [ and end with ]. It must only contain the list itself, nothing more.
        The response should be in the following format:
        [\"claim_1\", \"claim_2\", \"claim_3\"]
        """  # noqa: E501

        contents = [
            f"""[system instruction]
        {system_instruction}
        [content of article]
        {article.content}
        """
        ]

        response_text = await self._make_api_call_with_retry(
            model="gemini-2.0-flash",
            contents=contents,
            config=config,
            operation_name="generate_claims",
        )

        try:
            output = json.loads(response_text)
            response = []
            for clm in output:
                response.append(
                    Claim(
                        text=clm,
                        article_id=article.uuid,
                        source_id=article.source_id,
                        publish_date=article.publish_date,
                    )
                )
            return response

        except Exception:
            logging.exception("summarizer failed to generate claims")
            return []

    async def generate_title(
        self,
        summary: str,
        output_language: str = "arabic",
    ) -> str:
        config = types.GenerateContentConfig(
            max_output_tokens=40,
            temperature=0.1,
        )

        system_instruction = f"""
You are an assistant responsible of aggregating news happening in Lebanon.
You previously generated a summary for the news articles during a certain period.
Your task is to generate a title for those articles.
The title should be descriptive.
The title needs to be in the following language: {output_language}.
"""

        contents = [
            f"""[system instruction]
{system_instruction}
[Summary]
{summary}"""
        ]

        response_text = await self._make_api_call_with_retry(
            model="gemini-2.0-flash",
            contents=contents,
            config=config,
            operation_name="generate_title",
        )

        logging.info(
            f"generated a title of length {len(response_text)} for summary of"
            + f" length {len(summary)}"
        )
        return response_text

    async def generate_aggregated_claims(
        self,
        claims: list[Claim],
        output_language: str = "arabic",
    ) -> list[AggregatedClaim]:
        if len(claims) == 0:
            return []

        config = types.GenerateContentConfig(
            max_output_tokens=5000,
            temperature=0.1,
        )

        system_instruction = f"""
        You are an assistant responsible of aggregating news happening in Lebanon.
        Your task is to group given claims and summarize each group concisely in a single claim.
        You will be given a list of the claims to group. Please generate a summary for each group of claims, while preserving the claim ids
        and article ids, outputting the aggregated claim's text, the ids of the claims it grouped together and summarized, and the ids of the
        articles the claims originated from.
        Each aggregated claim should capture an important point or event.
        All related events or claims (cause, effect, problem, solution...) have to be considered as one event (thus grouped together into one aggregated claim).
        For the above condition, make sure that the claims grouped are related, and if any claims talk about the same event, add them to the group.
        Group closely related points into one aggregated claim.
        Avoid repetition or minor details.
        Avoid repeating the same event with slightly different wording.
        Aggregated claims should be concise and not include minor details.
        All important points or events covered in the claims have to be covered by the aggregated claims.
        Your aggregated claims needs to be in the following language: {output_language}.
        Do not include any text apart from the list of aggregated claims.
        Do not add any formatting or text before or after the list.
        Do not wrap the output in triple backticks (```), or apply any syntax highlighting or markdown formatting.
        Your response must start with [ and end with ]. It must only contain the list itself, nothing more.
        The claim list will be given in json format, each claim having a text, claim id, and article id attribute.
        Each aggregated claim has to be in json format, with a \"text\" field, an \"article_ids\" list field, and a \"claim_ids\" list field.
        The article ids and claim ids are taken directly from each claim in the group and added to the respective lists in the aggregated claim fields.
        The response should be in the following format:
        [aggregated_claim_1, aggregated_claim_2, aggregated_claim_3]
        """  # noqa: E501

        clm_ls = []
        for clm in claims:
            clm_ls.append(
                {
                    "text": clm.text,
                    "article_id": clm.article_id,
                    "claim_id": clm.uuid,
                }
            )
        contents = [
            f"""[system instruction]
        {system_instruction}
        [claim list]
        {clm_ls}
        """
        ]

        response_text = await self._make_api_call_with_retry(
            model="gemini-2.0-flash",
            contents=contents,
            config=config,
            operation_name="generate_aggregated_claims",
        )

        try:
            output = json.loads(response_text)
            response: list[AggregatedClaim] = []
            claim_ids = set(claim.uuid for claim in claims)
            article_ids = set(claim.article_id for claim in claims)
            for aggclm in output:
                aggregated_claim = AggregatedClaim(**aggclm)
                clm_ls_is_subset = set(aggregated_claim.claim_ids).issubset(claim_ids)
                art_ls_is_subset = set(aggregated_claim.article_ids).issubset(
                    article_ids
                )
                if art_ls_is_subset and clm_ls_is_subset:
                    response.append(aggregated_claim)
                else:
                    if not clm_ls_is_subset:
                        logging.info(
                            "Function created non-existent claim IDs in the output.\n"
                        )
                    if not art_ls_is_subset:
                        logging.info(
                            "Function created non-existent article IDs in the output.\n"
                        )

            for claim in claims:
                clm_id_found = False
                art_id_found = False
                for aggclm in response:
                    if claim.uuid in aggclm.claim_ids:
                        clm_id_found = True
                    if claim.article_id in aggclm.article_ids:
                        art_id_found = True
                if not clm_id_found:
                    logging.info(f"Claim ID {claim.uuid} not found in output.\n")
                if not art_id_found:
                    logging.info(f"Article ID {claim.article_id} not found in output\n")

            return response

        except Exception:
            logging.exception("summarizer failed to generate aggregated claims")
            return []
