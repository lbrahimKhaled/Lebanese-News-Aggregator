import importlib
import importlib.metadata
import logging
import os
import sys
from datetime import datetime, timezone

import azure.functions as func
from dotenv import load_dotenv
from lna_crawlers_new.crawler_runner import CrawlerRunner
from lna_crawlers_new.crawlers.aljadeed_crawler import AlJadeedCrawler
from lna_crawlers_new.crawlers.alnahar_crawler import AlnaharCrawler
from lna_crawlers_new.crawlers.mayadeen_crawler import MayadeenCrawler
from lna_crawlers_new.crawlers.mtv_crawler import MtvCrawler

is_local = os.environ.get("AZURE_FUNCTIONS_ENVIRONMENT") == "Development"

bp = func.Blueprint()


@bp.timer_trigger(
    schedule="0 */30 * * * *",
    arg_name="myTimer",
    run_on_startup=is_local,  # Only run on startup in local environment
    use_monitor=False,
)
async def crawler_function(myTimer: func.TimerRequest) -> None:
    logging.info(f"Python path: {sys.path}")
    logging.info(f"Python interpreter: {sys.executable}")
    execution_start_time = datetime.now(timezone.utc)
    logging.info("Crawler Function executed at %s", execution_start_time)
    version = importlib.metadata.version("lna_db")
    logging.info(f"lna_db version: {version}")

    load_dotenv()

    logging.info("calling time based crawler")
    crawler = CrawlerRunner(
        database_username=str(os.environ.get("username_of_db")),
        database_password=str(os.environ.get("password_of_db")),
        mongo_uri_part2=str(os.environ.get("mongo_uri_part2")),
        crawlers=[MayadeenCrawler(), AlJadeedCrawler(), AlnaharCrawler(), MtvCrawler()],
    )
    await crawler.run_and_save()
    logging.info("done with time based crawler")
