"""Extract the "complaints by bank group / entity group" tables from the reports.

These tables say how many complaints were received against each group:
public sector banks, private sector banks, foreign banks, NBFCs, and so on.
They have the same shape in every report (one row per group, one column per
year), so one script handles all of them.

  Report   Table                                             PDF page  Years
  2018-19  Appendix XI   Bank group-wise classification        57      2016-17 to 2018-19 (BOS: banks only)
  2019-20  Appendix 2.9  Bank-group wise classification        74      2017-18 to 2019-20 (BOS: banks only)
  2021-22  Table 1.5     Entity-type wise receipt              31      2019-20, 2020-21, 2021-22 + 2021-22 split
  2022-23  Table 1.4     Regulated Entity type-wise receipt    21      2020-21 to 2022-23
  2023-24  Appendix 1.4  RE group-wise receipt                 36      2021-22 to 2023-24
  2024-25  Appendix 1.4  RE group-wise receipt                 38      2022-23 to 2024-25
  2025-26  Appendix 1.3  RE group-wise receipt                 31      2023-24 to 2025-26

Method: pdfplumber's table finder. Each group's row has its label in the first
cell and one count per year in the other cells. Some cells hold "count\nshare%";
we keep the count (the first line). Rows with no label (shares only) are skipped.
Footnote marks (*, #, $) are removed from numbers.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_entity_groups.py
Output:
    data/extracted/entity_groups.csv
"""
import csv
import re
from pathlib import Path

import pdfplumber

from pdf_helpers import IS_COUNT, join_label, parse_indian_number

OUT = Path("data/extracted/entity_groups.csv")
COLUMNS = ["report", "year", "entity_group_as_printed", "is_total", "complaints", "note",
           "source_table", "source_page_pdf", "source_page_printed"]

BOS_ONLY = "Banking Ombudsman Scheme only (complaints against banks); year runs July-June"
TABLES = [
    {"report": "2018-19", "page": 57, "offset": 10, "find": "Nationalized Banks",
     "source": "Appendix XI - Bank group-wise classification",
     "years": ["2016-17", "2017-18", "2018-19"], "note": BOS_ONLY},
    {"report": "2019-20", "page": 74, "offset": 17, "find": "Nationalized Banks",
     "source": "Appendix 2.9 - Bank-group wise classification",
     "years": ["2017-18", "2018-19", "2019-20"], "note": BOS_ONLY},
    {"report": "2021-22", "page": 31, "offset": 20, "find": "Entity Group",
     "source": "Table 1.5: Entity-type wise receipt of complaints at the ORBIOs",
     "years": ["2019-20", "2020-21 (Apr-Mar)", "2021-22",
               "2021-22 (Apr 1-Nov 11)", "2021-22 (Nov 12-Mar 31)"],
     "note": "all schemes; 2019-20 runs July-June"},
    {"report": "2022-23", "page": 21, "offset": 13, "find": "Entity type",
     "source": "Table 1.4: Regulated Entity type-wise receipt of complaints at the ORBIOs",
     "years": ["2020-21 (Apr-Mar)", "2021-22", "2022-23"], "note": "all schemes"},
    {"report": "2023-24", "page": 36, "offset": 16, "find": "Entity type",
     "source": "Appendix 1.4: Regulated Entity group-wise receipt of complaints at the ORBIOs",
     "years": ["2021-22", "2022-23", "2023-24"], "note": "all schemes"},
    {"report": "2024-25", "page": 38, "offset": 16, "find": "Entity type",
     "source": "Appendix 1.4: Regulated Entity group-wise receipt of complaints at the ORBIOs",
     "years": ["2022-23", "2023-24", "2024-25"], "note": "all schemes"},
    {"report": "2025-26", "page": 31, "offset": 14, "find": "Entity type",
     "source": "Appendix 1.3: Regulated Entity group-wise receipt of complaints at the ORBIOs",
     "years": ["2023-24", "2024-25", "2025-26"], "note": "all schemes"},
]

# Notes from the reports' footnotes, attached to specific rows.
FOOTNOTES = {
    ("2021-22", "Public Sector Banks", "2021-22"):
        "includes complaints against SBI Cards, which was under BOS until RB-IOS (report footnote #)",
    ("2023-24", "Others", "2023-24"): "includes 7 complaints against Local Area Banks (report footnote *)",
    ("2021-22", "Total", "2021-22"):
        "apart from these, 1,13,688 complaints were closed at CRPC under RB-IOS (report footnote *)",
}


def first_line_number(cell):
    """'94,275\\n30.96%' -> '94,275'; '1,54,725#' -> '1,54,725'; 'abc' -> None."""
    if not cell:
        return None
    first = cell.strip().split("\n")[0].strip().rstrip("*#$")
    return first if IS_COUNT.match(first) else None


def clean_label(cell):
    label = ""
    for piece in cell.split("\n"):
        label = join_label(label, piece.strip())
    # drop footnote marks glued to the name: "Others*", "Credit Information Companies5"
    return re.sub(r"(?<=[A-Za-z])[*#$\d]+$", "", label).strip()


def extract_table(pdf, spec):
    page = pdf.pages[spec["page"] - 1]
    table = next(t for t in page.extract_tables()
                 if any(spec["find"] in (c or "") for r in t for c in r))
    n = len(spec["years"])
    rows = []
    for row in table:
        cells = [c for c in row if c is not None and c.strip()]
        if not cells or first_line_number(cells[0]) or cells[0].strip().endswith("%"):
            continue  # a row without a label: shares only
        label = clean_label(cells[0])
        counts = [x for x in (first_line_number(c) for c in cells[1:]) if x is not None]
        if len(counts) < n:
            continue  # a heading row
        for year, count in zip(spec["years"], counts[:n]):
            notes = [spec["note"]]
            if (spec["report"], label, year) in FOOTNOTES:
                notes.append(FOOTNOTES[(spec["report"], label, year)])
            rows.append({
                "report": spec["report"], "year": year, "entity_group_as_printed": label,
                "is_total": label == "Total",
                "complaints": parse_indian_number(count, dash_means_zero=False),
                "note": "; ".join(notes),
                "source_table": spec["source"], "source_page_pdf": spec["page"],
                "source_page_printed": spec["page"] - spec["offset"],
            })
    return rows


def main():
    rows = []
    for spec in TABLES:
        with pdfplumber.open(Path(f"data/raw_pdfs/ombudsman_{spec['report']}.pdf")) as pdf:
            rows += extract_table(pdf, spec)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
