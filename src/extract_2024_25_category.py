"""Extract Appendix 1.6 "Category wise receipt of complaints at ORBIOs"
from the RBI Ombudsman Annual Report 2024-25.

Where it is:  PDF pages 40-41 (printed pages 24-25).
What it holds: complaint counts by category, split by entity group
               (Banks, NBFCs, NBPSPs, Credit Information Companies),
               for three years: 2022-23, 2023-24 and 2024-25.
Under each count, the table prints that count as a share (%) of its group total.

Why we read the TEXT and not pdfplumber's table finder:
the table finder merges the NBPSP rows into one cell on page 40.
The text is regular: one line of three counts, then one line of three
percentages. A simple line-by-line parser handles that reliably.

The 2025-26 report uses the same layout, so extract() takes the file, pages
and years as arguments; src/extract_2025_26_category.py reuses it.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2024_25_category.py
Output:
    data/extracted/2024-25_appendix_1_6_category.csv
"""
import csv
from pathlib import Path

from pdf_helpers import (CATEGORY_COLUMNS, COUNT_ROW, PCT_ROW, page_lines,
                         parse_indian_number, parse_pct)

PDF = Path("data/raw_pdfs/ombudsman_2024-25.pdf")
OUT = Path("data/extracted/2024-25_appendix_1_6_category.csv")
PAGES = [40, 41]
SOURCE_TABLE = "Appendix 1.6: Category wise receipt of complaints at ORBIOs"
REPORT = "2024-25"
YEARS = ["2022-23", "2023-24", "2024-25"]  # the three columns, left to right

# Section headings in the table -> short entity-group names we store.
SECTIONS = {
    "Complaints against banks": "Banks",
    "Complaints against NBFCs": "NBFCs",
    "Complaints against NBPSPs": "NBPSPs",
    "Complaints against Credit Information Companies": "CICs",
}


def extract(pdf=PDF, pages=PAGES, years=YEARS, report=REPORT,
            source_table=SOURCE_TABLE, page_offset=16):
    rows = []           # finished output rows
    group = None        # which section we are in (Banks, NBFCs, ...)
    pending = None      # last count row, waiting for its % line

    for page, line in page_lines(pdf, pages):
        # 1. A section heading starts a new entity group.
        if line in SECTIONS:
            group = SECTIONS[line]
            continue

        # 2. A line of three counts: a category row or a "Total (...)" row.
        m = COUNT_ROW.match(line)
        if m and group:
            label = m.group(1)
            counts = [parse_indian_number(x) for x in m.groups()[1:]]
            is_total = label.startswith("Total")
            for year, count in zip(years, counts):
                rows.append({
                    "report": report,
                    "year": year,
                    "entity_group": group,
                    "category_as_printed": label,
                    "is_group_total": is_total,
                    "complaints": count,
                    "share_of_group_pct": None,  # filled from the next line
                    "note": "",
                    "source_table": source_table,
                    "source_page_pdf": page,
                    "source_page_printed": page - page_offset,
                })
            # Category rows are followed by a % line; total rows are not.
            pending = None if is_total else rows[-3:]
            continue

        # 3. A line of three percentages belongs to the count row just above.
        m = PCT_ROW.match(line)
        if m and pending:
            for row, pct in zip(pending, m.groups()):
                row["share_of_group_pct"] = parse_pct(pct)
            pending = None

    return rows


def main():
    rows = extract()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CATEGORY_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
