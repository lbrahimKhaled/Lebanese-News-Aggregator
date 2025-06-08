from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient
from lna_db.models.news import Article
from lna_db.core.types import Language
from lna_crawlers.mayadeen_alnahar_crawlers.function_app import scrape_mayadeen_rss, scrape_alnahar
# pyre-ignore-all-errors
import logging
import pandas as pd
from asyncio import run
dataset = []
good_links = set()
garbage_links = set()

from dotenv import load_dotenv
import os
load_dotenv()

async def main(scraper, html):
    # 1. Connect Motor client
    mongo_uri = os.getenv("MONGO_URI")
    print(mongo_uri)
    client = AsyncIOMotorClient(mongo_uri)
    db = client["my_db"]
    await init_beanie(
        database=db,
        document_models=[Article],
    )
    scraper(html)


def process_links(url):
    try:
        for i in url.split('/'):
            try:
                add = int(i)
                return add
            except:
                logging.info("ballbal")
    except:
        logging.info("not able to split")

def test_annahar():
    filepath = 'annahar/annahar.csv'
    df = pd.read_csv(filepath)
    with open("annahar/alnahar.html", 'r' , encoding = 'utf-8') as file:
        annahar_html = file.read()
    if __name__ == '__main__':
        run(main(scrape_alnahar , annahar_html))
    #now dataset has the annahar articles
    set_annahar_links = set(df['main_articles-href']) | set(df['categ_articles-href'])
    processed_links = {}
    for i in set_annahar_links:
        processed_links[process_links(i)] = i
    fal = 0
    missing = set_annahar_links
    for ar in dataset:
        if (process_links(ar.url)) not in processed_links:
            fal += 1
        else:
            missing.remove(processed_links[process_links(ar.url)])
    print("annahar testing")
    print("there is", fal, "articles scraped by us and not in dataset")
    print(100*(len(dataset) - fal) / len(processed_links),"% of the available articles that we scraped") 

test_annahar()