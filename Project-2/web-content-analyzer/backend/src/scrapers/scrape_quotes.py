import requests
from bs4 import BeautifulSoup
import os
from ..utils.url_utils import validate_url

# --- Create folder for raw data if not exists ---
raw_data_dir = os.path.join(os.path.dirname(__file__), "../data/raw")
os.makedirs(raw_data_dir, exist_ok=True)

output_file = os.path.join(raw_data_dir, "quotes.txt")

# --- Target URL ---
url = "https://quotes.toscrape.com/"

# Validate URL before fetching
if not validate_url(url):
    print("Configured scrape URL is not allowed by validate_url()")
    exit(1)

# --- Fetch page ---
response = requests.get(url)
if response.status_code != 200:
    print(f"Failed to fetch page: {response.status_code}")
    exit()

# --- Parse HTML ---
soup = BeautifulSoup(response.text, "html.parser")
quotes = soup.find_all("div", class_="quote")

# --- Extract quotes and authors ---
with open(output_file, "w", encoding="utf-8") as f:
    for quote in quotes:
        text = quote.find("span", class_="text").get_text(strip=True)
        author = quote.find("small", class_="author").get_text(strip=True)
        f.write(f"{text} — {author}\n")

print(f"Scraping completed! {len(quotes)} quotes saved to {output_file}")
