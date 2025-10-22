import requests
from bs4 import BeautifulSoup
import random
from typing import Optional
from urllib.parse import urlparse
from ..utils.url_utils import validate_url

# Example of safe content wrapper
class ScrapedContent:
    def __init__(self, url: str, html: str):
        self.url = url
        self.html = html

class WebScraperService:
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.1 Safari/605.1.15",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:116.0) Gecko/20100101 Firefox/116.0"
    ]

    def __init__(self):
        self.session = requests.Session()

    def _validate_url(self, url: str) -> bool:
        """Wrapper around shared validate_url for compatibility."""
        return validate_url(url)

    def scrape_url(self, url: str, timeout: int = 10) -> Optional[ScrapedContent]:
        """Scrape the page safely"""
        if not self._validate_url(url):
            print("URL validation failed")
            return None

        headers = {"User-Agent": random.choice(self.USER_AGENTS)}

        try:
            response = self.session.get(url, headers=headers, timeout=timeout)
            if response.status_code == 200 and "text/html" in response.headers.get("Content-Type", ""):
                return ScrapedContent(url=url, html=response.text)
            else:
                print(f"Failed to fetch content, status: {response.status_code}")
                return None
        except requests.RequestException as e:
            print(f"Request error: {e}")
            return None
