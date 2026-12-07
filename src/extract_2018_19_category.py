"""Extract the category-wise complaint tables from the RBI Ombudsman
Annual Report 2018-19.

This report predates the 2021 integrated scheme. It covers two separate schemes,
each with its own category table:

  Table 1  "Category-wise Distribution of Complaints"
           Banking Ombudsman Scheme 2006 (BOS), complaints against banks.
           PDF page 18 (printed page 8). Years 2016-17, 2017-18, 2018-19.
  Table 11 "Ground wise distribution of Complaints"
           Ombudsman Scheme for NBFCs 2018. PDF page 30 (printed page 20).
           Years 2017-18 and 2018-19.

How this layout differs from the later reports (so the method differs too):
  * Count and share are in ONE cell: "31,769 (24.25%)". The share is a % of
    all BOS complaints that year.
  * Long category names wrap onto a second line, and in Table 11 the plain
    text comes out in a jumbled order. pdfplumber's TABLE finder reads both
    tables cleanly, so here we use extract_tables(), not text lines.
  * The years run July-June, not April-March.
  * A dash means "not applicable": Mobile / Electronic Banking and Para-Banking
    became complaint grounds only from July 2017 (report, PDF p21).
  * The NBFC scheme started in Feb 2018, so its 2017-18 column is about
    4 months (report summary, PDF p9).

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2018_19_category.py
Output:
    data/extracted/2018-19_category.csv
"""
import csv
import re
from pathlib import Path

import pdfplumber

from pdf_helpers import CATEGORY_COLUMNS, parse_indian_number, parse_pct

PDF = Path("data/raw_pdfs/ombudsman_2018-19.pdf")
OUT = Path("data/extracted/2018-19_category.csv")
PAGE_OFFSET = 10  # PDF page = printed page + 10 in this report
REPORT = "2018-19"

NOTE_BOS = "Banking Ombudsman Scheme 2006; year runs July-June"
NOTE_NEW_GROUND = ("not applicable: ground added to BOS w.e.f. July 2017 "
                   "(dash in report; see PDF p21)")
NOTE_NBFC = "Ombudsman Scheme for NBFCs 2018; year runs July-June"
NOTE_NBFC_PART_YEAR = "scheme began Feb 2018: about 4 months only (report summary, PDF p9)"

# "31,769 (24.25%)" -> count "31,769" and share "24.25%"
COUNT_AND_PCT = re.compile(r"^([\d,]+)\s*\(([\d.]+%)\)$")


def find_table(page, first_cell_test):
    """Return the table on the page whose first cell passes the test."""
    for table in page.extract_tables():
        if first_cell_test(table):
            return table
    raise ValueError(f"table not found on page {page.page_number}")


def clean_label(text):
    """Join a wrapped category name back into one line."""
    return " ".join(text.split())


def base_row(year, group, label, is_total, page, source_table):
    return {
        "report": REPORT, "year": year, "entity_group": group,
        "category_as_printed": label, "is_group_total": is_total,
        "complaints": None, "share_of_group_pct": None, "note": "",
        "source_table": source_table,
        "source_page_pdf": page, "source_page_printed": page - PAGE_OFFSET,
    }


def extract_bos(pdf):
    page_no = 18
    source = "Table 1 - Category-wise Distribution of Complaints (BOS)"
    # Table 1 is the one whose second row is the years header.
    table = find_table(pdf.pages[page_no - 1],
                       lambda t: len(t) > 1 and t[1][1:] == ["2016-17", "2017-18", "2018-19"])
    years = table[1][1:]
    rows = []
    for cells in table[2:]:  # skip the two header rows
        label = clean_label(cells[0])
        is_total = label == "Total"
        for year, cell in zip(years, cells[1:]):
            row = base_row(year, "Banks", label, is_total, page_no, source)
            notes = [NOTE_BOS]
            cell = cell.strip()
            m = COUNT_AND_PCT.match(cell)
            if m:                      # "31,769 (24.25%)"
                row["complaints"] = parse_indian_number(m.group(1))
                row["share_of_group_pct"] = parse_pct(m.group(2))
            elif cell == "-":          # ground did not exist yet
                notes.append(NOTE_NEW_GROUND)
            else:                      # total row: a plain number
                row["complaints"] = parse_indian_number(cell)
            row["note"] = "; ".join(notes)
            rows.append(row)
    return rows


def extract_nbfc(pdf):
    page_no = 30
    source = "Table 11 - Ground wise distribution of Complaints (NBFC-Os)"
    table = find_table(pdf.pages[page_no - 1], lambda t: t[0][0] == "Complaint Category")
    years = table[0][1:]  # ["2017-18", "2018-19"]
    rows = []
    for cells in table[1:]:
        label = clean_label(cells[0])
        for year, cell in zip(years, cells[1:]):
            row = base_row(year, "NBFCs", label, label == "Total", page_no, source)
            row["complaints"] = parse_indian_number(cell)
            notes = [NOTE_NBFC]
            if year == "2017-18":
                notes.append(NOTE_NBFC_PART_YEAR)
            row["note"] = "; ".join(notes)
            rows.append(row)
    return rows


def main():
    with pdfplumber.open(PDF) as pdf:
        rows = extract_bos(pdf) + extract_nbfc(pdf)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CATEGORY_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
