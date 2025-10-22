import sys
import os

# Add backend/src to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from processors.content_extractor import ContentExtractor
from scrapers.web_scraper import WebScraperService

# --- Test the pipeline ---
scraper = WebScraperService()
extractor = ContentExtractor()

content = scraper.scrape_url("https://example.com")

if content:
    extracted = extractor.extract(content.html)
    print("Title:", extracted.title)
    print("Metadata:", extracted.metadata)
    print("Text snippet:", extracted.text[:300])
else:
    print("Scraping failed, cannot extract content")
