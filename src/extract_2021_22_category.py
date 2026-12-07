"""Extract the category-wise complaint tables from the RBI Ombudsman
Annual Report 2021-22 (April 1, 2021 to March 31, 2022).

This is the year of the scheme change. Until Nov 11, 2021 complaints were
handled under three schemes (BOS, OSNBFC, OSDT). From Nov 12, 2021 they were
handled under the Reserve Bank - Integrated Ombudsman Scheme (RB-IOS).
PDF page = printed page + 20 (from page footers; the report's contents list is one page off).

Five tables are extracted:
  Appendix 1.1  FULL YEAR (Apr 2021-Mar 2022), all schemes combined, sorted
                into the OLD category names, by entity group (Banks, NBFCs,
                NBPSPs). PDF pages 81-83. This is the main table for trends.
  Table 2.4     BOS only, Apr 1 - Nov 11, 2021.        PDF page 42.
  Table 3.3     OSNBFC only, Apr 1 - Nov 11, 2021.     PDF page 50.
  Table 4.4     OSDT only, Apr 1 - Nov 11, 2021.       PDF pages 57-58.
  Table 5.1     RB-IOS only, Nov 12, 2021 - Mar 31, 2022, all entities,
                NEW category names.                     PDF page 67.

Method: pdfplumber's table finder + parse_cell_rows() from pdf_helpers.
In this report the table finder gives one clean row per category.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2021_22_category.py
Output:
    data/extracted/2021-22_category.csv
"""
import csv
from pathlib import Path

import pdfplumber

from pdf_helpers import CATEGORY_COLUMNS, parse_cell_rows, parse_indian_number, parse_pct

PDF = Path("data/raw_pdfs/ombudsman_2021-22.pdf")
OUT = Path("data/extracted/2021-22_category.csv")
PAGE_OFFSET = 20  # from page footers; the contents list in this report is one page off
REPORT = "2021-22"

PRE = "2021-22 (Apr 1-Nov 11)"   # old schemes, before RB-IOS
POST = "2021-22 (Nov 12-Mar 31)"  # RB-IOS
OLD_COLS = ["2019-20", "2020-21 (Apr-Mar)", PRE]

YEAR_NOTES = {
    "2019-20": "year runs July 2019-June 2020",
    "2020-21 (Apr-Mar)": "April 2020-March 2021 (12 months)",
    "2021-22": ("full year Apr 2021-Mar 2022: old schemes to Nov 11 + RB-IOS from Nov 12, "
                "sorted into old categories; report says not strictly comparable"),
    PRE: "old scheme only, Apr 1-Nov 11 2021 (about 7.5 months)",
    POST: "RB-IOS only, Nov 12 2021-Mar 31 2022 (about 4.5 months); new category names",
}

TABLES = [
    {"source": "Appendix 1.1: Category wise receipt of complaints under the Ombudsman Schemes",
     "pages": [81, 82, 83],
     "find": ["Complaints against banks", "Complaints against NBFCs", "Total (NBPSPs)"],
     "years": ["2019-20", "2020-21 (Apr-Mar)", "2021-22"],
     "sections": {"Complaints against banks": "Banks", "Complaints against NBFCs": "NBFCs",
                  "Complaints against NBPSPs": "NBPSPs"}},
    {"source": "Table 2.4: Category wise receipt of complaints under the BOS",
     "pages": [42], "find": ["ATM / Debit Cards"], "years": OLD_COLS, "group": "Banks"},
    {"source": "Table 3.3: Category-wise distribution of complaints (ONBFCOs)",
     "pages": [50], "find": ["Non-adherence to FPC"], "years": OLD_COLS, "group": "NBFCs"},
    {"source": "Table 4.4: Category-wise distribution of complaints (OODTs)",
     "pages": [57, 58], "find": ["Fund Transfers", "Out of Subject"],
     "years": OLD_COLS, "group": "OSDT"},
    {"source": "Table 5.1: Category-wise distribution of complaints received at ORBIOs (RB-IOS)",
     "pages": [67], "find": ["Total"], "years": [POST], "group": "All entities (RB-IOS)"},
]


def table_rows(pdf, spec):
    """Rows of the wanted table on each page (the table containing the 'find' text)."""
    rows, pages = [], []
    for page_no, key in zip(spec["pages"], spec["find"]):
        for table in pdf.pages[page_no - 1].extract_tables():
            if any(key in (c or "") for r in table for c in r):
                rows += table
                pages += [page_no] * len(table)
                break
        else:
            raise ValueError(f"{spec['source']}: no table with '{key}' on page {page_no}")
    return rows, pages


def extract_table(pdf, spec):
    rows, pages = table_rows(pdf, spec)
    entries = parse_cell_rows(rows, spec.get("sections"), pages)
    out = []
    for e in entries:
        group = e["section"] or spec["group"]
        is_total = e["label"].startswith("Total") or e["label"] == "Grand Total"
        if e["label"] == "Grand Total":
            group = "All groups"
        pcts = e["pcts"] or [None] * len(spec["years"])
        for year, count, pct in zip(spec["years"], e["counts"], pcts):
            note = YEAR_NOTES[year]
            if e["label"] == "Grand Total" and year == "2021-22":
                note += ("; report footnote: apart from these, 1,13,688 complaints "
                         "were closed at CRPC under RB-IOS")
            out.append({
                "report": REPORT, "year": year, "entity_group": group,
                "category_as_printed": e["label"], "is_group_total": is_total,
                "complaints": parse_indian_number(count),
                "share_of_group_pct": parse_pct(pct) if pct else None,
                "note": note,
                "source_table": spec["source"],
                "source_page_pdf": e["page"],
                "source_page_printed": e["page"] - PAGE_OFFSET,
            })
    return out


def main():
    rows = []
    with pdfplumber.open(PDF) as pdf:
        for spec in TABLES:
            rows += extract_table(pdf, spec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CATEGORY_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
