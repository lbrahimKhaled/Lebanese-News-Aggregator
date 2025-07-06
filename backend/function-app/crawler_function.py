import importlib
import importlib.metadata
import logging
import os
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
    execution_start_time = datetime.now(timezone.utc)
    try:
        lna_db_version = importlib.metadata.version("lna_db")
        lna_crawlers_version = importlib.metadata.version("lna_crawlers")
        with open("version.txt") as f:
            deployment_version = f.read().strip()
        logging.info(
            f"Crawler Function executed at {execution_start_time}, "
            + f"Deployment version: {deployment_version}, "
            + f"lna_db version: {lna_db_version}, "
            + f"lna_crawlers version: {lna_crawlers_version}, "
        )
    except FileNotFoundError:
        logging.warning("version.txt not found, deployment version unknown")
        deployment_version = "unknown"
    load_dotenv()
    crawler = CrawlerRunner(
        database_username=str(os.environ.get("username_of_db")),
        database_password=str(os.environ.get("password_of_db")),
        mongo_uri_part2=str(os.environ.get("mongo_uri_part2")),
        crawlers=[MayadeenCrawler(), AlJadeedCrawler(), AlnaharCrawler(), MtvCrawler()],
    )
    await crawler.run_and_save()
    logging.info("done with time based crawler")
