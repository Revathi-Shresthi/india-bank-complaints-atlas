"""Extract the category-wise complaint tables from the RBI Ombudsman
Annual Report 2019-20 (July 1, 2019 to June 30, 2020).

This report covers three separate schemes, each with its own category table:

  Table 2.2  "Category-wise distribution and share of complaints"
             Banking Ombudsman Scheme 2006 (BOS). PDF pages 27-28 (printed 10-11).
             Years 2017-18, 2018-19, 2019-20.
  Table 3.4  "Category-wise distribution of complaints"
             Ombudsman Scheme for NBFCs 2018. PDF pages 44-45 (printed 27-28).
             Years 2017-18, 2018-19, 2019-20.
  Table 4.5  "Category wise distribution of complaints"
             Ombudsman Scheme for Digital Transactions 2019 (OSDT).
             PDF page 54 (printed 37). Year 2019-20 only.

Method: pdfplumber's table finder + parse_grid() from pdf_helpers.
In these tables one category is spread over several rows (counts row,
percentages row, and extra rows when the name wraps). parse_grid() puts each
category back together. See its docstring.

RBI error handled here: in Table 3.4 (NBFCs) the printed % for 2017-18 and
2018-19 were divided by the 2019-20 total (19,432), not by their own year's
total. Example: 338 complaints in 2017-18 printed as 1.74% (= 338 / 19,432).
We do NOT store those wrong % values. The note column keeps the printed value.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2019_20_category.py
Output:
    data/extracted/2019-20_category.csv
"""
import csv
from pathlib import Path

import pdfplumber

from pdf_helpers import CATEGORY_COLUMNS, parse_grid, parse_indian_number, parse_pct

PDF = Path("data/raw_pdfs/ombudsman_2019-20.pdf")
OUT = Path("data/extracted/2019-20_category.csv")
PAGE_OFFSET = 17  # PDF page = printed page + 17 in this report
REPORT = "2019-20"

# Each table: where it is, which years, and how to recognise it on its pages.
TABLES = [
    {
        "group": "Banks",
        "source": "Table 2.2 - Category-wise distribution and share of complaints (BOS)",
        "pages": [27, 28],
        "years": ["2017-18", "2018-19", "2019-20"],
        # The table finder also returns other tables on these pages;
        # pick the one(s) that contain this text.
        "must_contain": "Total|ATM / Debit Cards|Failure to meet commitments",
        "skip_words": ("Category", "2017-18", "Complaints received"),
        "note": "Banking Ombudsman Scheme 2006; year runs July-June",
    },
    {
        "group": "NBFCs",
        "source": "Table 3.4 - Category-wise distribution of complaints (ONBFCOs)",
        "pages": [44, 45],
        "years": ["2017-18", "2018-19", "2019-20"],
        "must_contain": "Non-adherence to FPC|Delay in repayment of deposits",
        "skip_words": ("Complaint category",),
        "note": "Ombudsman Scheme for NBFCs 2018; year runs July-June",
    },
    {
        "group": "OSDT",
        "source": "Table 4.5 - Category wise distribution of complaints (OODTs)",
        "pages": [54],
        "years": ["2019-20"],
        "must_contain": "Fund Transfers/ UPI/ BBPS/ Bharat QR Code",
        "skip_words": (),
        "note": "Ombudsman Scheme for Digital Transactions 2019; year runs July-June",
    },
]

NOTE_NBFC_PART_YEAR = "scheme began Feb 2018: about 4 months only"
NOTE_WRONG_PCT = ("% not stored: report printed {pct} which is count / 19,432 "
                  "(the 2019-20 total), not this year's total")


def table_rows(pdf, spec):
    """All rows of the wanted table, across its pages, in reading order."""
    keys = spec["must_contain"].split("|")
    rows = []
    for page_no in spec["pages"]:
        for table in pdf.pages[page_no - 1].extract_tables():
            flat = " ".join(c for r in table for c in r if c)
            if any(k in flat for k in keys):
                rows += [(page_no, r) for r in table]
                break  # one matching table per page
    return rows


def extract_table(pdf, spec):
    page_rows = table_rows(pdf, spec)
    entries = parse_grid([r for _, r in page_rows], len(spec["years"]), spec["skip_words"])

    # Find the page each category starts on, for source_page columns.
    def page_of(label):
        first_word = label.split()[0] if label else ""
        for page_no, r in page_rows:
            if any(c and c.strip().startswith(first_word) for c in r):
                return page_no
        return spec["pages"][-1]

    out = []
    for e in entries:
        is_total = e["label"] == "Total"
        page_no = page_of(e["label"])
        pcts = e["pcts"] or [None] * len(spec["years"])
        for year, count, pct in zip(spec["years"], e["counts"], pcts):
            notes = [spec["note"]]
            share = parse_pct(pct) if pct else None
            if spec["group"] == "NBFCs" and year == "2017-18":
                notes.append(NOTE_NBFC_PART_YEAR)
            if spec["group"] == "NBFCs" and year != "2019-20" and pct:
                notes.append(NOTE_WRONG_PCT.format(pct=pct))
                share = None
            if is_total and share == 100.0:
                share = None  # the total row's 100% is not a category share
            out.append({
                "report": REPORT, "year": year, "entity_group": spec["group"],
                "category_as_printed": e["label"], "is_group_total": is_total,
                "complaints": parse_indian_number(count),
                "share_of_group_pct": share,
                "note": "; ".join(notes),
                "source_table": spec["source"],
                "source_page_pdf": page_no,
                "source_page_printed": page_no - PAGE_OFFSET,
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
