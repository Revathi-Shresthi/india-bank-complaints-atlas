"""Extract Appendix 1.5 "Category-wise receipt of complaints at ORBIOs"
from the RBI Ombudsman Annual Report 2025-26.

Where it is:  PDF pages 33-34 (printed pages 19-20). PDF page = printed + 14.
What it holds: the same layout as Appendix 1.6 of the 2024-25 report
               (Banks, NBFCs, NBPSPs, CICs; label and counts on one line,
               percentages on the next), for 2023-24, 2024-25 and 2025-26.

So this script does not need its own parser: it calls extract() from
extract_2024_25_category.py with this report's file, pages and years.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2025_26_category.py
Output:
    data/extracted/2025-26_category.csv
"""
import csv
from pathlib import Path

from extract_2024_25_category import extract
from pdf_helpers import CATEGORY_COLUMNS

PDF = Path("data/raw_pdfs/ombudsman_2025-26.pdf")
OUT = Path("data/extracted/2025-26_category.csv")


def main():
    rows = extract(
        pdf=PDF,
        pages=[33, 34],
        years=["2023-24", "2024-25", "2025-26"],
        report="2025-26",
        source_table="Appendix 1.5: Category-wise receipt of complaints at ORBIOs",
        page_offset=14,
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CATEGORY_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
