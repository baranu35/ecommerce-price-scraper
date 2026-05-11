"""
Product Analytics
=================
Analyze scraped product data and generate insights.
Price distribution, category analysis, rating correlations, etc.
"""

import logging
from dataclasses import asdict
from collections import Counter

logger = logging.getLogger(__name__)


class ProductAnalytics:
    """
    Analyze scraped product data and generate useful insights.
    Works with Product dataclass instances from the scraper.
    """

    def __init__(self, products: list):
        self.products = products
        self.data = [asdict(p) for p in products]

    # ── Price Analysis ─────────────────────────────────────────────
    def price_summary(self) -> dict:
        """Calculate price statistics."""
        prices = [p["price"] for p in self.data if p["price"] > 0]

        if not prices:
            return {"error": "No price data available"}

        sorted_prices = sorted(prices)
        n = len(sorted_prices)
        median = (
            sorted_prices[n // 2]
            if n % 2 == 1
            else (sorted_prices[n // 2 - 1] + sorted_prices[n // 2]) / 2
        )

        return {
            "count": n,
            "mean": round(sum(prices) / n, 2),
            "median": round(median, 2),
            "min": round(min(prices), 2),
            "max": round(max(prices), 2),
            "std_dev": round(
                (sum((p - sum(prices) / n) ** 2 for p in prices) / n) ** 0.5, 2
            ),
        }

    # ── Category Analysis ──────────────────────────────────────────
    def category_breakdown(self) -> list[dict]:
        """
        Breakdown by category: count, avg price, price range.
        Sorted by product count descending.
        """
        categories = {}

        for p in self.data:
            cat = p.get("category") or "Unknown"
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(p["price"])

        result = []
        for cat, prices in sorted(categories.items(), key=lambda x: -len(x[1])):
            result.append({
                "category": cat,
                "count": len(prices),
                "avg_price": round(sum(prices) / len(prices), 2),
                "min_price": round(min(prices), 2),
                "max_price": round(max(prices), 2),
            })

        return result

    # ── Rating Analysis ────────────────────────────────────────────
    def rating_distribution(self) -> dict:
        """Distribution of product ratings."""
        ratings = [p["rating"] for p in self.data if p["rating"] is not None]
        counter = Counter(ratings)

        total = len(ratings)
        distribution = {}
        for rating in range(5, 0, -1):
            count = counter.get(rating, 0)
            distribution[f"{rating}_stars"] = {
                "count": count,
                "percentage": round(count / total * 100, 1) if total > 0 else 0,
            }

        avg = round(sum(ratings) / total, 2) if total else 0

        return {
            "total_rated": total,
            "average_rating": avg,
            "distribution": distribution,
        }

    # ── Availability Analysis ──────────────────────────────────────
    def availability_summary(self) -> dict:
        """Count of in-stock vs out-of-stock products."""
        in_stock = sum(1 for p in self.data if "in stock" in p.get("availability", "").lower())
        out_of_stock = len(self.data) - in_stock

        return {
            "in_stock": in_stock,
            "out_of_stock": out_of_stock,
            "in_stock_percentage": round(in_stock / len(self.data) * 100, 1) if self.data else 0,
        }

    # ── Price Brackets ─────────────────────────────────────────────
    def price_brackets(self, brackets: list[tuple] = None) -> list[dict]:
        """
        Group products into price brackets.
        Default brackets: 0-10, 10-20, 20-30, 30-40, 40-50, 50+
        """
        if brackets is None:
            brackets = [
                (0, 10), (10, 20), (20, 30),
                (30, 40), (40, 50), (50, float("inf")),
            ]

        result = []
        for low, high in brackets:
            products_in_bracket = [
                p for p in self.data if low <= p["price"] < high
            ]
            label = f"£{low}-£{high}" if high != float("inf") else f"£{low}+"
            result.append({
                "bracket": label,
                "count": len(products_in_bracket),
                "percentage": round(len(products_in_bracket) / len(self.data) * 100, 1) if self.data else 0,
            })

        return result

    # ── Top Products ───────────────────────────────────────────────
    def top_products(self, by: str = "price", n: int = 10, ascending: bool = False) -> list[dict]:
        """
        Get top N products sorted by a given field.

        Args:
            by: Field to sort by ('price', 'rating')
            n: Number of products to return
            ascending: Sort order (False = highest first)
        """
        valid = [p for p in self.data if p.get(by) is not None]
        sorted_products = sorted(valid, key=lambda x: x[by], reverse=not ascending)

        return [
            {
                "title": p["title"],
                "price": p["price"],
                "rating": p["rating"],
                "category": p["category"],
            }
            for p in sorted_products[:n]
        ]

    # ── Full Report ────────────────────────────────────────────────
    def generate_report(self) -> dict:
        """Generate a comprehensive analysis report."""
        return {
            "total_products": len(self.data),
            "price_summary": self.price_summary(),
            "category_breakdown": self.category_breakdown(),
            "rating_distribution": self.rating_distribution(),
            "availability": self.availability_summary(),
            "price_brackets": self.price_brackets(),
            "top_expensive": self.top_products(by="price", n=5),
            "top_cheapest": self.top_products(by="price", n=5, ascending=True),
            "top_rated": self.top_products(by="rating", n=5),
        }

    def print_report(self):
        """Print a formatted text report to the console."""
        report = self.generate_report()

        print("\n" + "=" * 60)
        print("  PRODUCT ANALYSIS REPORT")
        print("=" * 60)

        # Price Summary
        ps = report["price_summary"]
        print(f"\n📊 PRICE SUMMARY ({ps['count']} products)")
        print(f"   Average: £{ps['mean']}")
        print(f"   Median:  £{ps['median']}")
        print(f"   Range:   £{ps['min']} — £{ps['max']}")
        print(f"   Std Dev: £{ps['std_dev']}")

        # Rating Distribution
        rd = report["rating_distribution"]
        print(f"\n⭐ RATINGS (avg: {rd['average_rating']})")
        for key, val in rd["distribution"].items():
            stars = key.replace("_stars", "")
            bar = "█" * int(val["percentage"] / 3)
            print(f"   {stars}★  {bar} {val['count']} ({val['percentage']}%)")

        # Availability
        av = report["availability"]
        print(f"\n📦 AVAILABILITY")
        print(f"   In Stock:     {av['in_stock']} ({av['in_stock_percentage']}%)")
        print(f"   Out of Stock: {av['out_of_stock']}")

        # Price Brackets
        print(f"\n💰 PRICE DISTRIBUTION")
        for bracket in report["price_brackets"]:
            bar = "█" * int(bracket["percentage"] / 3)
            print(f"   {bracket['bracket']:>10}  {bar} {bracket['count']} ({bracket['percentage']}%)")

        # Top Categories
        print(f"\n📂 TOP CATEGORIES")
        for cat in report["category_breakdown"][:8]:
            print(f"   {cat['category']:<25} {cat['count']:>3} products  (avg £{cat['avg_price']})")

        # Top Expensive
        print(f"\n🔝 MOST EXPENSIVE")
        for p in report["top_expensive"]:
            print(f"   £{p['price']:<8} {p['title'][:45]}")

        # Top Cheapest
        print(f"\n🏷️  CHEAPEST")
        for p in report["top_cheapest"]:
            print(f"   £{p['price']:<8} {p['title'][:45]}")

        print("\n" + "=" * 60)
