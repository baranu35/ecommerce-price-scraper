"""
E-Commerce Product Scraper
===========================
A robust, configurable web scraper that extracts product data from
e-commerce websites. Supports pagination, retry logic, rate limiting,
and multiple export formats (CSV, JSON, Excel).

Author: [Your Name]
License: MIT
"""

import requests
from bs4 import BeautifulSoup
import time
import random
import logging
from dataclasses import dataclass, field, asdict
from typing import Optional

# ── Logging Setup ──────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s │ %(levelname)-7s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Data Models ────────────────────────────────────────────────────
@dataclass
class Product:
    """Represents a single scraped product."""
    title: str
    price: float
    currency: str
    availability: str
    rating: Optional[int] = None
    category: str = ""
    description: str = ""
    url: str = ""
    image_url: str = ""
    upc: str = ""


@dataclass
class ScraperConfig:
    """Configuration for the scraper behavior."""
    base_url: str = "https://books.toscrape.com"
    max_pages: int = 0          # 0 = scrape all pages
    delay_min: float = 1.0      # minimum delay between requests (seconds)
    delay_max: float = 3.0      # maximum delay between requests (seconds)
    max_retries: int = 3        # retry failed requests up to N times
    timeout: int = 30           # request timeout in seconds
    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
    headers: dict = field(default_factory=dict)

    def __post_init__(self):
        if not self.headers:
            self.headers = {
                "User-Agent": self.user_agent,
                "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                "Accept-Language": "en-US,en;q=0.9",
                "Accept-Encoding": "gzip, deflate, br",
                "Connection": "keep-alive",
            }


# ── Rating Mapper ──────────────────────────────────────────────────
RATING_MAP = {
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
}


# ── Core Scraper ───────────────────────────────────────────────────
class EcommerceScraper:
    """
    A production-grade e-commerce scraper with:
    - Automatic pagination detection & traversal
    - Polite rate limiting with randomized delays
    - Exponential backoff retry logic
    - Detailed product page scraping
    - Comprehensive error handling & logging
    """

    def __init__(self, config: Optional[ScraperConfig] = None):
        self.config = config or ScraperConfig()
        self.session = requests.Session()
        self.session.headers.update(self.config.headers)
        self.products: list[Product] = []
        self.stats = {
            "pages_scraped": 0,
            "products_found": 0,
            "errors": 0,
            "retries": 0,
        }

    # ── HTTP Layer ─────────────────────────────────────────────────
    def _fetch(self, url: str) -> Optional[BeautifulSoup]:
        """
        Fetch a URL with retry logic and exponential backoff.
        Returns a BeautifulSoup object or None on failure.
        """
        for attempt in range(1, self.config.max_retries + 1):
            try:
                response = self.session.get(url, timeout=self.config.timeout)
                response.raise_for_status()

                return BeautifulSoup(response.text, "html.parser")

            except requests.exceptions.HTTPError as e:
                status = e.response.status_code if e.response else "?"
                logger.warning(f"HTTP {status} on {url} (attempt {attempt}/{self.config.max_retries})")

                if status == 404:
                    logger.error(f"Page not found: {url}")
                    return None

                if status == 429:
                    wait = 2 ** attempt * 5
                    logger.warning(f"Rate limited. Waiting {wait}s...")
                    time.sleep(wait)

            except requests.exceptions.ConnectionError:
                logger.warning(f"Connection error on {url} (attempt {attempt})")

            except requests.exceptions.Timeout:
                logger.warning(f"Timeout on {url} (attempt {attempt})")

            except Exception as e:
                logger.error(f"Unexpected error: {e}")
                self.stats["errors"] += 1
                return None

            # Exponential backoff between retries
            if attempt < self.config.max_retries:
                wait = 2 ** attempt + random.uniform(0, 1)
                self.stats["retries"] += 1
                logger.info(f"Retrying in {wait:.1f}s...")
                time.sleep(wait)

        self.stats["errors"] += 1
        logger.error(f"Failed after {self.config.max_retries} attempts: {url}")
        return None

    def _polite_delay(self):
        """Random delay between requests to avoid overloading the server."""
        delay = random.uniform(self.config.delay_min, self.config.delay_max)
        time.sleep(delay)

    # ── Parsing Layer ──────────────────────────────────────────────
    def _parse_listing_page(self, soup: BeautifulSoup) -> list[dict]:
        """
        Parse a product listing page and extract basic info + detail URLs.
        Returns a list of dicts with partial product data.
        """
        items = []
        product_cards = soup.select("article.product_pod")

        for card in product_cards:
            try:
                # Title & URL
                title_tag = card.select_one("h3 a")
                title = title_tag["title"] if title_tag else "Unknown"
                relative_url = title_tag["href"] if title_tag else ""

                # Build absolute URL
                if relative_url.startswith("catalogue/"):
                    detail_url = f"{self.config.base_url}/{relative_url}"
                elif relative_url.startswith("../"):
                    detail_url = f"{self.config.base_url}/catalogue/{relative_url.lstrip('../')}"
                else:
                    detail_url = f"{self.config.base_url}/catalogue/{relative_url}"

                # Price
                price_tag = card.select_one("p.price_color")
                price_text = price_tag.get_text(strip=True) if price_tag else "0"
                currency = price_text[0] if price_text else "£"
                price = float(price_text.replace("£", "").replace("€", "").replace("$", "").strip())

                # Availability
                stock_tag = card.select_one("p.instock, p.availability")
                availability = stock_tag.get_text(strip=True) if stock_tag else "Unknown"

                # Rating
                rating_tag = card.select_one("p.star-rating")
                rating = None
                if rating_tag:
                    for cls in rating_tag.get("class", []):
                        if cls.lower() in RATING_MAP:
                            rating = RATING_MAP[cls.lower()]
                            break

                # Image
                img_tag = card.select_one("div.image_container img")
                img_src = img_tag["src"] if img_tag else ""
                if img_src and not img_src.startswith("http"):
                    img_src = f"{self.config.base_url}/{img_src.lstrip('/')}"

                items.append({
                    "title": title,
                    "price": price,
                    "currency": currency,
                    "availability": availability,
                    "rating": rating,
                    "url": detail_url,
                    "image_url": img_src,
                })

            except Exception as e:
                logger.warning(f"Error parsing product card: {e}")
                self.stats["errors"] += 1
                continue

        return items

    def _parse_detail_page(self, soup: BeautifulSoup) -> dict:
        """
        Parse a product detail page for additional info
        (description, category, UPC).
        """
        details = {}

        try:
            # Category (from breadcrumb)
            breadcrumbs = soup.select("ul.breadcrumb li")
            if len(breadcrumbs) >= 3:
                details["category"] = breadcrumbs[2].get_text(strip=True)

            # Description
            desc_tag = soup.select_one("#product_description ~ p")
            if desc_tag:
                details["description"] = desc_tag.get_text(strip=True)

            # Product Information Table (UPC, etc.)
            info_table = soup.select("table.table-striped tr")
            for row in info_table:
                header = row.select_one("th")
                value = row.select_one("td")
                if header and value:
                    key = header.get_text(strip=True).lower()
                    if key == "upc":
                        details["upc"] = value.get_text(strip=True)

        except Exception as e:
            logger.warning(f"Error parsing detail page: {e}")

        return details

    def _get_next_page_url(self, soup: BeautifulSoup, current_url: str) -> Optional[str]:
        """Find the 'next' page link if it exists."""
        next_btn = soup.select_one("li.next a")
        if not next_btn:
            return None

        next_href = next_btn["href"]

        # Handle relative URLs
        if "catalogue/" in current_url:
            base = current_url.rsplit("/", 1)[0]
            return f"{base}/{next_href}"
        else:
            return f"{self.config.base_url}/catalogue/{next_href}"

    # ── Main Scrape Logic ──────────────────────────────────────────
    def scrape(self, include_details: bool = True) -> list[Product]:
        """
        Main entry point. Scrapes all product listing pages,
        optionally fetches detail pages for extra info.

        Args:
            include_details: If True, visit each product's detail page
                             for description, category, and UPC.

        Returns:
            List of Product dataclass instances.
        """
        logger.info("=" * 60)
        logger.info(f"Starting scrape: {self.config.base_url}")
        logger.info(f"Max pages: {'All' if self.config.max_pages == 0 else self.config.max_pages}")
        logger.info(f"Detail pages: {'Yes' if include_details else 'No'}")
        logger.info("=" * 60)

        self.products = []
        current_url = f"{self.config.base_url}/catalogue/page-1.html"
        page_num = 1

        while current_url:
            # Check page limit
            if self.config.max_pages > 0 and page_num > self.config.max_pages:
                logger.info(f"Reached page limit ({self.config.max_pages})")
                break

            logger.info(f"Scraping page {page_num}: {current_url}")
            soup = self._fetch(current_url)

            if not soup:
                logger.error(f"Could not fetch page {page_num}. Stopping.")
                break

            # Parse listing page
            items = self._parse_listing_page(soup)
            logger.info(f"  Found {len(items)} products on page {page_num}")

            # Optionally fetch detail pages
            for i, item in enumerate(items, 1):
                if include_details and item.get("url"):
                    logger.info(f"  Fetching details [{i}/{len(items)}]: {item['title'][:50]}...")
                    self._polite_delay()
                    detail_soup = self._fetch(item["url"])
                    if detail_soup:
                        extra = self._parse_detail_page(detail_soup)
                        item.update(extra)

                # Create Product object
                product = Product(
                    title=item.get("title", ""),
                    price=item.get("price", 0.0),
                    currency=item.get("currency", "£"),
                    availability=item.get("availability", ""),
                    rating=item.get("rating"),
                    category=item.get("category", ""),
                    description=item.get("description", ""),
                    url=item.get("url", ""),
                    image_url=item.get("image_url", ""),
                    upc=item.get("upc", ""),
                )
                self.products.append(product)

            self.stats["pages_scraped"] += 1
            self.stats["products_found"] = len(self.products)

            # Find next page
            current_url = self._get_next_page_url(soup, current_url)
            page_num += 1

            if current_url:
                self._polite_delay()

        self._print_summary()
        return self.products

    def _print_summary(self):
        """Print scraping summary statistics."""
        logger.info("=" * 60)
        logger.info("SCRAPE COMPLETE")
        logger.info(f"  Pages scraped : {self.stats['pages_scraped']}")
        logger.info(f"  Products found: {self.stats['products_found']}")
        logger.info(f"  Errors        : {self.stats['errors']}")
        logger.info(f"  Retries       : {self.stats['retries']}")
        logger.info("=" * 60)

    # ── Utility ────────────────────────────────────────────────────
    def to_dicts(self) -> list[dict]:
        """Convert products to a list of dictionaries."""
        return [asdict(p) for p in self.products]
