from src.scrapers.web_scraper import WebScraperService

scraper = WebScraperService()
content = scraper.scrape_url("https://example.com")

if content:
    print("Scraping successful!")
    print(content.html[:500])  # print first 500 chars
else:
    print("Scraping failed")
