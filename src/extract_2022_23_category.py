"""Extract Table 1.5 "Category wise receipt of complaints at ORBIOs"
from the RBI Ombudsman Annual Report 2022-23 (April 2022 - March 2023),
the first full year of the Reserve Bank - Integrated Ombudsman Scheme.

Where it is:  PDF pages 22-23 (printed pages 9-10). PDF page = printed + 13.
              In this report the table is in Chapter 1, not in an appendix.
What it holds: Banks, NBFCs, PSOs/PSPs and CICs, for 2020-21, 2021-22 and
               2022-23 (all April-March), in the NEW category names. The two
               earlier years were re-sorted into these names by RBI.

Method: pdfplumber's table finder + parse_cell_rows() from pdf_helpers
(one row per category, then one row of percentages), as for 2021-22.

Footnotes in the report, kept in the note column:
  # 2020-21: complaints under BOS, OSNBFC and OSDT
  $ 2021-22: complaints under BOS, OSNBFC, OSDT and RB-IOS 2021
  & 2022-23: complaints under RB-IOS 2021
  "The data for the three years is not strictly comparable as the complaints
  received from November 12, 2021 to March 31, 2022 and FY 2022-23 exclude
  the complaints handled at CRPC."
A dash for CICs in 2020-21 and 2021-22 means "not applicable": CICs came
under RB-IOS on Sep 1, 2022.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2022_23_category.py
Output:
    data/extracted/2022-23_category.csv
"""
import csv
from pathlib import Path

import pdfplumber

from pdf_helpers import CATEGORY_COLUMNS, parse_cell_rows, parse_indian_number, parse_pct

PDF = Path("data/raw_pdfs/ombudsman_2022-23.pdf")
OUT = Path("data/extracted/2022-23_category.csv")
PAGES = [22, 23]
PAGE_OFFSET = 13
REPORT = "2022-23"
SOURCE_TABLE = "Table 1.5: Category wise receipt of complaints at ORBIOs"
YEARS = ["2020-21 (Apr-Mar)", "2021-22", "2022-23"]

SECTIONS = {
    "Complaints against banks": "Banks",
    "Complaints against NBFCs": "NBFCs",
    "Complaints against PSOs/PSPs": "PSOs/PSPs",
    "Complaints against Credit Information Companies": "CICs",
}

NOT_COMPARABLE = ("report: the three years are not strictly comparable "
                  "(Nov 12 2021 onwards excludes complaints handled at CRPC)")
YEAR_NOTES = {
    "2020-21 (Apr-Mar)": "BOS, OSNBFC and OSDT (report footnote #); " + NOT_COMPARABLE,
    "2021-22": "BOS, OSNBFC, OSDT and RB-IOS 2021 (report footnote $); " + NOT_COMPARABLE,
    "2022-23": "RB-IOS 2021 (report footnote &); " + NOT_COMPARABLE,
}
NOTE_CIC_NA = "not applicable: CICs under RB-IOS only from 1 Sep 2022 (dash in report)"


def table_rows(pdf):
    """The category table's rows on each page: the table containing 'Nature of Complaints'."""
    rows, pages = [], []
    for page_no in PAGES:
        for table in pdf.pages[page_no - 1].extract_tables():
            if table and (table[0][0] or "").startswith("Nature of Complaints"):
                rows += table
                pages += [page_no] * len(table)
                break
    return rows, pages


def main():
    with pdfplumber.open(PDF) as pdf:
        rows, pages = table_rows(pdf)
    entries = parse_cell_rows(rows, SECTIONS, pages)

    out = []
    for e in entries:
        pcts = e["pcts"] or [None] * len(YEARS)
        for year, count, pct in zip(YEARS, e["counts"], pcts):
            value = parse_indian_number(count, dash_means_zero=False)
            note = YEAR_NOTES[year]
            if value is None:
                note += "; " + NOTE_CIC_NA
            out.append({
                "report": REPORT, "year": year, "entity_group": e["section"],
                "category_as_printed": e["label"],
                "is_group_total": e["label"].startswith("Total"),
                "complaints": value,
                "share_of_group_pct": parse_pct(pct) if pct else None,
                "note": note,
                "source_table": SOURCE_TABLE,
                "source_page_pdf": e["page"],
                "source_page_printed": e["page"] - PAGE_OFFSET,
            })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CATEGORY_COLUMNS)
        writer.writeheader()
        writer.writerows(out)
    print(f"Wrote {len(out)} rows to {OUT}")


if __name__ == "__main__":
    main()
