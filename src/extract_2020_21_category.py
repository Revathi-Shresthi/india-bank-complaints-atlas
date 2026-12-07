"""Extract the category-wise complaint tables from the RBI Ombudsman
Annual Report 2020-21 (July 1, 2020 to March 31, 2021: 9 months).

Three schemes, three tables (PDF page = printed page + 20):
  Table 2.2  BOS 2006 (banks)             PDF page 28      (printed 8)
  Table 3.2  OSNBFC 2018 (NBFCs)          PDF pages 38-39  (printed 18-19)
  Table 4.4  OSDT 2019 (digital txns)     PDF page 46      (printed 26)

Each table has THREE columns:
  2019-20             July 2019 - June 2020 (the previous report's year)
  2020-21 (Apr-Mar)   April 2020 - March 2021, a full 12 months. It overlaps the
                      previous year by one quarter (Apr-Jun 2020; report footnote *).
                      This is the column to compare with 2021-22 onwards, which
                      are all April-March years.
  2020-21 (Jul-Mar)   July 2020 - March 2021, the report's own 9-month period.

Method: text lines + parse_text_table() from pdf_helpers. The table finder
gets confused by merged cells here (it repeats some numbers), but the text
is regular: "label n n n", maybe more label lines, then "p% p% p%".

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2020_21_category.py
Output:
    data/extracted/2020-21_category.csv
"""
import csv
from pathlib import Path

from pdf_helpers import (CATEGORY_COLUMNS, page_lines, parse_indian_number,
                         parse_pct, parse_text_table)

PDF = Path("data/raw_pdfs/ombudsman_2020-21.pdf")
OUT = Path("data/extracted/2020-21_category.csv")
PAGE_OFFSET = 20
REPORT = "2020-21"
YEARS = ["2019-20", "2020-21 (Apr-Mar)", "2020-21 (Jul-Mar)"]

YEAR_NOTES = {
    "2019-20": "year runs July 2019-June 2020",
    "2020-21 (Apr-Mar)": ("April 2020-March 2021 (12 months); overlaps 2019-20 by "
                          "Apr-Jun 2020 (report footnote *); same basis as 2021-22 onwards"),
    "2020-21 (Jul-Mar)": "report's own period: July 2020-March 2021, 9 months only",
}

TABLES = [
    {"group": "Banks", "scheme": "Banking Ombudsman Scheme 2006",
     "source": "Table 2.2 - Category-wise distribution and share of complaints (BOS)",
     "pages": [28], "title": "Table 2.2"},
    {"group": "NBFCs", "scheme": "Ombudsman Scheme for NBFCs 2018",
     "source": "Table 3.2 - Category-wise distribution of complaints (ONBFCOs)",
     "pages": [38, 39], "title": "Table 3.2"},
    {"group": "OSDT", "scheme": "Ombudsman Scheme for Digital Transactions 2019",
     "source": "Table 4.4 - Category-wise distribution of complaints (OODTs)",
     "pages": [46], "title": "Table 4.4"},
]


def is_heading(line):
    """Repeated column-heading lines inside the tables."""
    return ("2020-21*" in line or line.startswith("(Jul")
            or line in ("Complaint category", "Category"))


def extract_table(spec):
    lines = page_lines(PDF, spec["pages"])
    # Start just after the table's title line.
    start = next(i for i, (_, l) in enumerate(lines) if l.startswith(spec["title"]))
    entries = parse_text_table(lines[start + 1:], len(YEARS), skip_line=is_heading)

    rows = []
    for e in entries:
        is_total = e["label"] == "Total"
        pcts = e["pcts"] or [None] * len(YEARS)
        for year, count, pct in zip(YEARS, e["counts"], pcts):
            rows.append({
                "report": REPORT, "year": year, "entity_group": spec["group"],
                "category_as_printed": e["label"], "is_group_total": is_total,
                "complaints": parse_indian_number(count),
                "share_of_group_pct": parse_pct(pct) if pct else None,
                "note": f"{spec['scheme']}; {YEAR_NOTES[year]}",
                "source_table": spec["source"],
                "source_page_pdf": e["page"],
                "source_page_printed": e["page"] - PAGE_OFFSET,
            })
    return rows


def main():
    rows = []
    for spec in TABLES:
        rows += extract_table(spec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CATEGORY_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
