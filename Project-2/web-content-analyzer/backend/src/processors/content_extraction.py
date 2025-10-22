import logging
from typing import Dict, Optional, List

import requests
from bs4 import BeautifulSoup

from utils.url_utils import validate_url

logger = logging.getLogger(__name__)

# --------------------
# Fetch page content
# --------------------
def fetch_page_text(url: str, timeout: int = 10) -> str:
    """Fetch page at URL, parse HTML, return combined paragraph text."""
    if not validate_url(url):
        logger.warning("fetch_page_text: URL blocked: %s", url)
        return ""

    headers = {"User-Agent": "Mozilla/5.0 (compatible; WebContentAnalyzer/1.0)"}
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        resp.raise_for_status()
        html = resp.text
    except Exception as e:
        logger.exception("fetch_page_text: request failed for %s: %s", url, e)
        return ""

    try:
        soup = BeautifulSoup(html, "html.parser")
        for tag in soup(["script", "style", "header", "footer", "nav", "aside"]):
            tag.decompose()
        paragraphs = [p.get_text(separator=" ", strip=True) for p in soup.find_all("p")]
        return "\n\n".join([p for p in paragraphs if p])
    except Exception as e:
        logger.exception("fetch_page_text: parse failed for %s: %s", url, e)
        return ""

# --------------------
# Extract quotes
# --------------------
def extract_quotes(text: str) -> List[str]:
    """Extract quoted spans from text (straight and smart quotes)."""
    if not text or not isinstance(text, str):
        return []

    import re
    try:
        patterns = [r'"([^"]+)"', r"'([^']+)'", r'“([^”]+)”', r'‘([^’]+)’']
        results: List[str] = []
        for pat in patterns:
            results.extend([m.strip() for m in re.findall(pat, text) if m.strip()])

        # Deduplicate while preserving order
        seen = set()
        out: List[str] = []
        for q in results:
            if q not in seen:
                seen.add(q)
                out.append(q)
        return out
    except Exception as e:
        logger.exception("extract_quotes failed: %s", e)
        return []

# --------------------
# Analyze URL
# --------------------
def analyze_url(url: str) -> Dict[str, object]:
    """Fetch a page, extract quotes, and run content analysis.

    Returns a dict with keys:
    - metadata
    - quotes
    - analysis (summary, keywords, sentiment)
    """
    try:
        from .content_processor import analyze_content
    except Exception:
        # Fallback analysis if content_processor is unavailable
        def analyze_content(_text: str) -> Dict[str, object]:
            return {"summary": "", "keywords": [], "sentiment": "neutral"}

    text = fetch_page_text(url)
    if not text:
        quotes: List[str] = []
        analysis = {"summary": "", "keywords": [], "sentiment": "neutral"}
    else:
        try:
            quotes = extract_quotes(text)
        except Exception as e:
            logger.exception("extract_quotes failed for %s: %s", url, e)
            quotes = []

        try:
            analysis = analyze_content(text)
            if not isinstance(analysis, dict):
                analysis = {"summary": str(analysis), "keywords": [], "sentiment": "neutral"}
        except Exception as e:
            logger.exception("analyze_content failed for %s: %s", url, e)
            analysis = {"summary": "", "keywords": [], "sentiment": "neutral"}

    metadata = {"num_quotes": len(quotes)}
    return {"metadata": metadata, "quotes": quotes, "analysis": analysis}

# --------------------
# HTML Content Extractor (Optional class)
# --------------------
class ExtractedContent:
    def __init__(self, title: str, text: str, metadata: Dict[str, str]):
        self.title = title
        self.text = text
        self.metadata = metadata

class ContentExtractor:
    """Extract main content and metadata from raw HTML."""
    def extract(self, html: str) -> Optional[ExtractedContent]:
        try:
            soup = BeautifulSoup(html, "html.parser")
            title_tag = soup.find("title")
            title = title_tag.text.strip() if title_tag else ""

            for tag in soup(["script", "style", "header", "footer", "nav", "aside"]):
                tag.decompose()

            body = soup.find("body")
            text = body.get_text(separator="\n").strip() if body else ""

            metadata: Dict[str, str] = {}
            for meta in soup.find_all("meta"):
                if meta.get("name") and meta.get("content"):
                    metadata[meta.get("name").lower()] = meta.get("content")

            return ExtractedContent(title=title, text=text, metadata=metadata)
        except Exception as e:
            logger.exception("ContentExtractor.extract failed: %s", e)
            return None
