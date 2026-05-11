"""
Data Exporter
=============
Export scraped product data to multiple formats:
CSV, JSON, and Excel with formatting.
"""

import csv
import json
import os
import logging
from datetime import datetime
from dataclasses import asdict

logger = logging.getLogger(__name__)


class DataExporter:
    """
    Export product data to CSV, JSON, or Excel formats.
    All exports include timestamps and metadata.
    """

    def __init__(self, output_dir: str = "output"):
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)

    def _generate_filename(self, prefix: str, extension: str) -> str:
        """Generate a timestamped filename."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"{prefix}_{timestamp}.{extension}")

    # ── CSV Export ─────────────────────────────────────────────────
    def to_csv(self, products: list, filename: str = None) -> str:
        """
        Export products to a CSV file.

        Args:
            products: List of Product dataclass instances
            filename: Custom filename (auto-generated if None)

        Returns:
            Path to the created CSV file
        """
        filepath = filename or self._generate_filename("products", "csv")

        if not products:
            logger.warning("No products to export.")
            return filepath

        data = [asdict(p) for p in products]
        fieldnames = data[0].keys()

        with open(filepath, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(data)

        logger.info(f"CSV exported: {filepath} ({len(data)} rows)")
        return filepath

    # ── JSON Export ────────────────────────────────────────────────
    def to_json(self, products: list, filename: str = None) -> str:
        """
        Export products to a JSON file with metadata.

        Args:
            products: List of Product dataclass instances
            filename: Custom filename (auto-generated if None)

        Returns:
            Path to the created JSON file
        """
        filepath = filename or self._generate_filename("products", "json")

        data = [asdict(p) for p in products]

        output = {
            "metadata": {
                "scraped_at": datetime.now().isoformat(),
                "total_products": len(data),
                "source": products[0].url.split("/catalogue")[0] if products else "unknown",
            },
            "products": data,
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False)

        logger.info(f"JSON exported: {filepath} ({len(data)} products)")
        return filepath

    # ── Excel Export ───────────────────────────────────────────────
    def to_excel(self, products: list, filename: str = None) -> str:
        """
        Export products to a formatted Excel file with:
        - Auto-fitted column widths
        - Header styling
        - Number formatting for prices
        - Conditional formatting for ratings

        Args:
            products: List of Product dataclass instances
            filename: Custom filename (auto-generated if None)

        Returns:
            Path to the created Excel file
        """
        try:
            import openpyxl
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.utils import get_column_letter
        except ImportError:
            logger.error("openpyxl not installed. Run: pip install openpyxl")
            logger.info("Falling back to CSV export.")
            return self.to_csv(products)

        filepath = filename or self._generate_filename("products", "xlsx")

        if not products:
            logger.warning("No products to export.")
            return filepath

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Products"

        # ── Styles ─────────────────────────────────────────────────
        header_font = Font(name="Calibri", bold=True, color="FFFFFF", size=11)
        header_fill = PatternFill(start_color="2F5496", end_color="2F5496", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        thin_border = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )

        # Rating color fills
        rating_fills = {
            5: PatternFill(start_color="C6EFCE", fill_type="solid"),  # Green
            4: PatternFill(start_color="DDEBF7", fill_type="solid"),  # Light blue
            3: PatternFill(start_color="FFF2CC", fill_type="solid"),  # Yellow
            2: PatternFill(start_color="FCE4D6", fill_type="solid"),  # Orange
            1: PatternFill(start_color="FFC7CE", fill_type="solid"),  # Red
        }

        # ── Headers ────────────────────────────────────────────────
        headers = [
            "Title", "Price", "Currency", "Availability",
            "Rating (1-5)", "Category", "Description", "URL", "UPC"
        ]

        for col, header in enumerate(headers, 1):
            cell = ws.cell(row=1, column=col, value=header)
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment
            cell.border = thin_border

        # ── Data Rows ──────────────────────────────────────────────
        data = [asdict(p) for p in products]

        for row_idx, product in enumerate(data, 2):
            values = [
                product["title"],
                product["price"],
                product["currency"],
                product["availability"],
                product["rating"],
                product["category"],
                product["description"][:200] if product["description"] else "",
                product["url"],
                product["upc"],
            ]

            for col_idx, value in enumerate(values, 1):
                cell = ws.cell(row=row_idx, column=col_idx, value=value)
                cell.border = thin_border
                cell.alignment = Alignment(vertical="top", wrap_text=(col_idx == 7))

                # Price formatting
                if col_idx == 2:
                    cell.number_format = "#,##0.00"
                    cell.alignment = Alignment(horizontal="right")

                # Rating conditional formatting
                if col_idx == 5 and value in rating_fills:
                    cell.fill = rating_fills[value]
                    cell.alignment = Alignment(horizontal="center")

            # Alternate row coloring
            if row_idx % 2 == 0:
                for col_idx in range(1, len(values) + 1):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    if col_idx != 5 or (cell.value not in rating_fills):
                        cell.fill = PatternFill(start_color="F2F2F2", fill_type="solid")

        # ── Auto-fit Column Widths ─────────────────────────────────
        column_widths = {
            1: 40,   # Title
            2: 12,   # Price
            3: 10,   # Currency
            4: 15,   # Availability
            5: 12,   # Rating
            6: 20,   # Category
            7: 50,   # Description
            8: 50,   # URL
            9: 20,   # UPC
        }

        for col, width in column_widths.items():
            ws.column_dimensions[get_column_letter(col)].width = width

        # ── Freeze Header Row ──────────────────────────────────────
        ws.freeze_panes = "A2"

        # ── Auto-filter ────────────────────────────────────────────
        ws.auto_filter.ref = ws.dimensions

        # ── Summary Sheet ──────────────────────────────────────────
        ws_summary = wb.create_sheet("Summary")
        ws_summary.column_dimensions["A"].width = 25
        ws_summary.column_dimensions["B"].width = 30

        summary_data = [
            ("Scrape Summary", ""),
            ("", ""),
            ("Total Products", len(data)),
            ("Scrape Date", datetime.now().strftime("%Y-%m-%d %H:%M")),
            ("", ""),
            ("Price Statistics", ""),
            ("Average Price", round(sum(p["price"] for p in data) / len(data), 2) if data else 0),
            ("Minimum Price", min(p["price"] for p in data) if data else 0),
            ("Maximum Price", max(p["price"] for p in data) if data else 0),
            ("", ""),
            ("Rating Distribution", ""),
        ]

        # Rating distribution
        for rating in range(5, 0, -1):
            count = sum(1 for p in data if p["rating"] == rating)
            summary_data.append((f"  {rating} Stars", f"{count} products ({count/len(data)*100:.1f}%)"))

        # Category breakdown
        categories = {}
        for p in data:
            cat = p["category"] or "Unknown"
            categories[cat] = categories.get(cat, 0) + 1

        summary_data.append(("", ""))
        summary_data.append(("Categories", ""))
        for cat, count in sorted(categories.items(), key=lambda x: -x[1]):
            summary_data.append((f"  {cat}", f"{count} products"))

        for row_idx, (label, value) in enumerate(summary_data, 1):
            cell_a = ws_summary.cell(row=row_idx, column=1, value=label)
            cell_b = ws_summary.cell(row=row_idx, column=2, value=value)

            if label in ("Scrape Summary", "Price Statistics", "Rating Distribution", "Categories"):
                cell_a.font = Font(bold=True, size=12, color="2F5496")

        wb.save(filepath)
        logger.info(f"Excel exported: {filepath} ({len(data)} products)")
        return filepath
