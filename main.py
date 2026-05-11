#!/usr/bin/env python3
"""
E-Commerce Product Scraper — Main Entry Point
===============================================
Usage:
    python main.py                          # Scrape all pages, export all formats
    python main.py --pages 5                # Scrape first 5 pages only
    python main.py --format csv             # Export only CSV
    python main.py --no-details             # Skip detail pages (faster)
    python main.py --pages 3 --format json  # 3 pages, JSON only
    python main.py --analyze                # Run analysis after scraping

Examples:
    # Quick test (2 pages, no details, CSV only)
    python main.py --pages 2 --no-details --format csv

    # Full scrape with analysis
    python main.py --analyze

    # Custom URL (if you adapt the parser for another site)
    python main.py --url "https://books.toscrape.com" --pages 10
"""

import argparse
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.scraper import EcommerceScraper, ScraperConfig
from src.exporter import DataExporter
from src.analytics import ProductAnalytics


def parse_args():
    parser = argparse.ArgumentParser(
        description="Scrape product data from e-commerce websites.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --pages 3 --format csv
  python main.py --analyze
  python main.py --pages 5 --no-details --format json
        """,
    )
    parser.add_argument(
        "--url",
        default="https://books.toscrape.com",
        help="Base URL to scrape (default: books.toscrape.com)",
    )
    parser.add_argument(
        "--pages",
        type=int,
        default=0,
        help="Max pages to scrape. 0 = all pages (default: 0)",
    )
    parser.add_argument(
        "--format",
        choices=["csv", "json", "excel", "all"],
        default="all",
        help="Export format (default: all)",
    )
    parser.add_argument(
        "--output",
        default="output",
        help="Output directory (default: output/)",
    )
    parser.add_argument(
        "--no-details",
        action="store_true",
        help="Skip fetching individual product detail pages (faster)",
    )
    parser.add_argument(
        "--analyze",
        action="store_true",
        help="Run product analytics after scraping",
    )
    parser.add_argument(
        "--delay-min",
        type=float,
        default=1.0,
        help="Minimum delay between requests in seconds (default: 1.0)",
    )
    parser.add_argument(
        "--delay-max",
        type=float,
        default=3.0,
        help="Maximum delay between requests in seconds (default: 3.0)",
    )

    return parser.parse_args()


def main():
    args = parse_args()

    # ── Configure ──────────────────────────────────────────────────
    config = ScraperConfig(
        base_url=args.url.rstrip("/"),
        max_pages=args.pages,
        delay_min=args.delay_min,
        delay_max=args.delay_max,
    )

    # ── Scrape ─────────────────────────────────────────────────────
    scraper = EcommerceScraper(config)
    products = scraper.scrape(include_details=not args.no_details)

    if not products:
        print("\n❌ No products found. Check the URL and try again.")
        sys.exit(1)

    print(f"\n✅ Scraped {len(products)} products successfully!")

    # ── Export ─────────────────────────────────────────────────────
    exporter = DataExporter(output_dir=args.output)

    exported_files = []

    if args.format in ("csv", "all"):
        path = exporter.to_csv(products)
        exported_files.append(("CSV", path))

    if args.format in ("json", "all"):
        path = exporter.to_json(products)
        exported_files.append(("JSON", path))

    if args.format in ("excel", "all"):
        path = exporter.to_excel(products)
        exported_files.append(("Excel", path))

    print("\n📁 Exported files:")
    for fmt, path in exported_files:
        print(f"   {fmt:>6}: {path}")

    # ── Analyze ────────────────────────────────────────────────────
    if args.analyze:
        analytics = ProductAnalytics(products)
        analytics.print_report()

    print("\n🎉 Done! Check the output/ directory for your data.\n")


if __name__ == "__main__":
    main()
