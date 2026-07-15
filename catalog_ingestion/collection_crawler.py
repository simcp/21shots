import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from .utils import normalize_product_url


def extract_product_urls(html: str, collection_url: str, base_url: str) -> list[str]:
    soup = BeautifulSoup(html, "html.parser"); urls = set()
    for anchor in soup.select('a[href*="/products/"]'):
        href = anchor.get("href", "")
        if re.search(r"/products/[^/?#]+", href): urls.add(normalize_product_url(href, base_url).split("?", 1)[0])
    # Boost Commerce's public collection fallback contains complete Shopify
    # product objects but renders cards client-side, so no anchors exist yet.
    for handle in re.findall(r'"handle"\s*:\s*"([a-zA-Z0-9_-]+)"', html):
        urls.add(normalize_product_url(f"/products/{handle}", base_url))
    return sorted(urls)


def extract_next_page(html: str, current_url: str, collection_url: str) -> str | None:
    soup = BeautifulSoup(html, "html.parser")
    node = soup.find("link", rel="next") or soup.find("a", rel="next") or soup.select_one('a[aria-label*="Next" i]')
    if node and node.get("href"):
        candidate = urljoin(current_url, node["href"])
        if urlsplit(candidate).path.rstrip("/") == urlsplit(collection_url).path.rstrip("/"): return candidate
    return None
