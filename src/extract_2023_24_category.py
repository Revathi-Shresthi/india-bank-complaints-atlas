"""Extract Appendix 1.6 "Category wise receipt of complaints at ORBIOs"
from the RBI Ombudsman Annual Report 2023-24.

Where it is:  PDF page 38 (printed page 22).
What it holds: complaint counts by category, split by entity group
               (Banks, NBFCs, PSOs/PSPs, Credit Information Companies),
               for three years: 2021-22, 2022-23 and 2023-24.

How this layout differs from the 2024-25 report (so the parser differs too):
  * The counts come BEFORE the category name, on their own line:
        39,388 39,855 54,364            <- counts
        Mobile / electronic banking     <- category name
        14.69% 20.27% 22.48%            <- shares
    "Total (...)" rows are still one line: name and counts together.
  * A dash means "not applicable" for CICs in 2021-22: CICs came under the
    scheme only on 1 Sep 2022. We store an empty value, NOT zero.
  * 2021-22 straddles the scheme change of 12 Nov 2021. The report says
    it is "not strictly comparable", so every 2021-22 row gets a note.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_2023_24_category.py
Output:
    data/extracted/2023-24_appendix_1_6_category.csv
"""
import csv
from pathlib import Path

from pdf_helpers import (CATEGORY_COLUMNS, COUNT_ROW, COUNTS_ONLY, PCT_ROW,
                         page_lines, parse_indian_number, parse_pct)

PDF = Path("data/raw_pdfs/ombudsman_2023-24.pdf")
OUT = Path("data/extracted/2023-24_appendix_1_6_category.csv")
PAGES = [38]
PAGE_OFFSET = 16  # PDF page = printed page + 16 in this report
SOURCE_TABLE = "Appendix 1.6: Category wise receipt of complaints at ORBIOs"
REPORT = "2023-24"
YEARS = ["2021-22", "2022-23", "2023-24"]  # the three columns, left to right

SECTIONS = {
    "Complaints against banks": "Banks",
    "Complaints against NBFCs": "NBFCs",
    "Complaints against PSOs/PSPs": "PSOs/PSPs",  # called NBPSPs in 2024-25
    "Complaints against Credit Information Companies": "CICs",
}

# Notes copied from the report's footnotes, attached to the rows they apply to.
NOTE_2021_22 = ("2021-22 covers BOS, OSNBFC, OSDT and RB-IOS 2021; report says "
                "not strictly comparable due to scheme change of 12 Nov 2021")
NOTE_CIC_NA = "not applicable: CICs under RB-IOS only from 1 Sep 2022 (dash in report)"


def make_rows(group, label, counts_text, page, is_total):
    """Build the three output rows (one per year) for one line of the table."""
    rows = []
    for year, text in zip(YEARS, counts_text):
        count = parse_indian_number(text, dash_means_zero=False)
        notes = []
        if year == "2021-22":
            notes.append(NOTE_2021_22)
        if count is None and group == "CICs":
            notes.append(NOTE_CIC_NA)
        rows.append({
            "report": REPORT,
            "year": year,
            "entity_group": group,
            "category_as_printed": label,
            "is_group_total": is_total,
            "complaints": count,
            "share_of_group_pct": None,  # filled from the % line
            "note": "; ".join(notes),
            "source_table": SOURCE_TABLE,
            "source_page_pdf": page,
            "source_page_printed": page - PAGE_OFFSET,
        })
    return rows


def extract():
    rows = []
    group = None            # current section (Banks, NBFCs, ...)
    waiting_counts = None   # a counts-only line, waiting for its category name
    pending = None          # last category's rows, waiting for the % line

    for page, line in page_lines(PDF, PAGES):
        # 1. Section heading.
        if line in SECTIONS:
            group = SECTIONS[line]
            continue
        if group is None:
            continue  # still above the table (title, column headings)

        # 2. Three percentages: belong to the category just read.
        m = PCT_ROW.match(line)
        if m:
            if pending:
                for row, pct in zip(pending, m.groups()):
                    row["share_of_group_pct"] = parse_pct(pct)
                pending = None
            continue

        # 3. Three counts on their own: remember them until the name arrives.
        m = COUNTS_ONLY.match(line)
        if m:
            waiting_counts = m.groups()
            continue

        # 4. A "Total (...)" row: name and counts on one line.
        m = COUNT_ROW.match(line)
        if m and m.group(1).startswith("Total"):
            rows += make_rows(group, m.group(1), m.groups()[1:], page, is_total=True)
            continue

        # 5. Any other line straight after a counts-only line is the category name.
        if waiting_counts:
            new = make_rows(group, line, waiting_counts, page, is_total=False)
            rows += new
            pending = new
            waiting_counts = None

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
