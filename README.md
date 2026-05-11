# 🕷️ E-Commerce Product Scraper

A robust, production-grade Python web scraper for extracting product data from e-commerce websites. Features automatic pagination, retry logic with exponential backoff, rate limiting, and multi-format export (CSV, JSON, Excel).

## Features

- **Smart Pagination** — Automatically detects and follows "next page" links
- **Retry Logic** — Exponential backoff with configurable max retries
- **Rate Limiting** — Randomized delays between requests to respect server limits
- **Detail Scraping** — Optionally visits each product page for full details
- **Multi-Format Export** — CSV, JSON, and formatted Excel with charts
- **Built-in Analytics** — Price distribution, category breakdown, rating analysis
- **Clean Architecture** — Modular design, easy to extend for any website

## Quick Start

```bash
# Clone the repository
git clone https://github.com/YOUR_USERNAME/ecommerce-price-scraper.git
cd ecommerce-price-scraper

# Install dependencies
pip install -r requirements.txt

# Run the scraper (quick test: 3 pages, no details)
python main.py --pages 3 --no-details

# Full scrape with analysis
python main.py --analyze
```

## Usage

```bash
# Scrape all pages, export all formats
python main.py

# Scrape first 5 pages, CSV only
python main.py --pages 5 --format csv

# Fast mode (skip detail pages)
python main.py --no-details --format json

# Full scrape with analytics report
python main.py --analyze

# Custom delays (be extra polite)
python main.py --delay-min 2.0 --delay-max 5.0
```

## Command Line Options

| Option | Default | Description |
|--------|---------|-------------|
| `--url` | books.toscrape.com | Base URL to scrape |
| `--pages` | 0 (all) | Maximum pages to scrape |
| `--format` | all | Export format: csv, json, excel, all |
| `--output` | output/ | Output directory |
| `--no-details` | False | Skip product detail pages (faster) |
| `--analyze` | False | Run analytics after scraping |
| `--delay-min` | 1.0 | Min delay between requests (seconds) |
| `--delay-max` | 3.0 | Max delay between requests (seconds) |

## Use as a Library

```python
from src.scraper import EcommerceScraper, ScraperConfig
from src.exporter import DataExporter
from src.analytics import ProductAnalytics

# Configure
config = ScraperConfig(
    base_url="https://books.toscrape.com",
    max_pages=5,
    delay_min=1.0,
    delay_max=3.0,
)

# Scrape
scraper = EcommerceScraper(config)
products = scraper.scrape(include_details=True)

# Export
exporter = DataExporter(output_dir="output")
exporter.to_csv(products)
exporter.to_json(products)
exporter.to_excel(products)

# Analyze
analytics = ProductAnalytics(products)
analytics.print_report()

report = analytics.generate_report()
print(f"Average price: £{report['price_summary']['mean']}")
```

## Output Examples

### CSV
Clean, flat structure ready for import into any spreadsheet or database.

### JSON
Structured output with metadata (scrape timestamp, source URL, total count).

### Excel
Professionally formatted with:
- Color-coded headers
- Conditional formatting for ratings (green → red)
- Alternate row shading
- Auto-filters on every column
- Summary sheet with statistics

## Project Structure

```
ecommerce-price-scraper/
├── main.py              # CLI entry point
├── requirements.txt     # Python dependencies
├── README.md            # This file
├── src/
│   ├── __init__.py      # Package exports
│   ├── scraper.py       # Core scraping engine
│   ├── exporter.py      # CSV / JSON / Excel export
│   └── analytics.py     # Data analysis & reporting
└── output/              # Generated data files
```

## Extending for Other Websites

The scraper is designed to be modular. To adapt it for a different e-commerce site:

1. Subclass `EcommerceScraper`
2. Override `_parse_listing_page()` and `_parse_detail_page()` with the target site's selectors
3. Update `_get_next_page_url()` if pagination is different

```python
class CustomSiteScraper(EcommerceScraper):
    def _parse_listing_page(self, soup):
        items = []
        for card in soup.select("div.product-card"):
            items.append({
                "title": card.select_one("h2").text.strip(),
                "price": float(card.select_one(".price").text.replace("$", "")),
                # ... adapt selectors for the target site
            })
        return items
```

## Tech Stack

- **Python 3.10+**
- **Requests** — HTTP client with session management
- **BeautifulSoup4** — HTML parsing
- **openpyxl** — Excel file generation

## Responsible Scraping

This tool includes built-in rate limiting and follows best practices:
- Randomized delays between requests
- Respects `robots.txt` guidelines
- Configurable request timeouts
- User-Agent identification

Always ensure you comply with the target website's Terms of Service.

## License

MIT License — free for personal and commercial use.
