import csv
import os
from datetime import datetime

from dotenv import load_dotenv
from lna_db.db.mongo import init_database
from lna_db.models.news import Article


async def prepare_notebook():
    load_dotenv()

    await init_database(
        username=str(os.environ.get("username_of_db")),
        password=str(os.environ.get("password_of_db")),
        mongo_uri_part2=str(os.environ.get("mongo_uri_part2")),
    )


def print_article(article: Article):
    print("--------------------------------------------------------")
    print(f"title: {article.title}")
    print(f"url: {article.url}")
    print(f"img_url: {article.image_url}")
    content = ""
    if len(article.content) < 300:
        content = article.content
    else:
        content = article.content[:150] + "..." + article.content[-150:]
    print(f"content: {content}")
    print("--------------------------------------------------------")


def export_articles_to_csv(
    articles: list[Article],
    experiment: str,
    output_dir: str = "csv",
) -> str:
    """
    Exports a list of Article objects to a timestamped CSV file.

    The filename is generated as:
      articles_exported_{experiment}_{YYYYMMDD_HHMMSS}.csv

    :param articles: List of Article objects to export
    :param experiment: Name of the experiment (used in filename)
    :param output_dir: Directory where the CSV will be saved
    (default: current directory)
    :return: The full path to the created CSV file
    """
    # Ensure output directory exists
    os.makedirs(output_dir, exist_ok=True)

    # Generate timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"articles_exported_{experiment}_{timestamp}.csv"
    filepath = os.path.join(output_dir, filename)

    # Prepare CSV
    fieldnames = ["title", "url", "img_url", "content"]
    with open(filepath, mode="w", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        for article in articles:
            writer.writerow(
                {
                    "title": article.title,
                    "url": article.url,
                    "img_url": article.image_url,
                    "content": article.content,
                }
            )

    return filepath
