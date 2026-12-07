"""Extract the bank group-wise "complaint conversion ratio" from the reports.

WHAT IT IS (2022-23 report, para 1.24): "the proportion of complaints received
against the concerned bank group at the ORBIOs vis-a-vis the total number of
complaints received at the respective bank group from their customers".
Example: 2% means 2 of every 100 complaints a bank group received from its
customers ended up with the RBI Ombudsman. LOWER is better: fewer complaints
needed escalation.

WHERE IT IS: only as a bar chart, with each value printed as a label on its bar.
  Report   Chart       PDF page  Years
  2021-22  Chart 1.9      37     2020-21, 2021-22
  2022-23  Chart 1.6      28     2020-21, 2021-22, 2022-23
  2023-24  Chart 1.10     24     2021-22, 2022-23, 2023-24
  2024-25  Chart 1.12     25     2022-23, 2023-24, 2024-25
  The 2025-26 report does not publish it.

HOW WE READ A CHART: the labels are printed sideways (rotated, so the text
comes out backwards: "%11.2" is 2.11%) or one character per line. So we:
  1. Take the characters inside the chart area that are digits, "." or "%"
     and are not on a line of ordinary text (the chart title, the legend).
  2. Group them into columns by their x position (one column = one label),
     read each column top to bottom, and reverse it if it starts with "%".
  3. Sort the labels left to right. The bars are grouped by bank group
     (in the order printed under the chart), and within a group by year
     (in the order of the legend). So label k belongs to
     group k // number_of_years and year k % number_of_years.
The tests check this against the label heights (a bigger value must sit
higher on the page) and against the other reports that print the same year.

Run from the project folder:
    .venv\\Scripts\\python src\\extract_conversion_ratio.py
Output:
    data/extracted/conversion_ratio.csv
"""
import csv
import re
from pathlib import Path

import pdfplumber

OUT = Path("data/extracted/conversion_ratio.csv")
COLUMNS = ["report", "year", "bank_group_as_printed", "conversion_ratio_pct",
           "label_bottom", "source_table", "source_page_pdf", "source_page_printed"]

CHARTS = [
    {"report": "2021-22", "page": 37, "offset": 20, "source": "Chart 1.9 Complaint Conversion Ratio",
     "groups": ["Public Sector Banks", "Private Sector Banks", "Foreign Banks",
                "Small Finance Banks", "Scheduled Payments Banks"],
     "years": ["2020-21", "2021-22"]},
    {"report": "2022-23", "page": 28, "offset": 13, "source": "Chart 1.6: Complaint Conversion Ratio",
     "groups": ["Public Sector Banks", "Private Sector Banks", "Foreign Banks",
                "Small Finance Banks", "Scheduled Payments Banks"],
     "years": ["2020-21", "2021-22", "2022-23"]},
    {"report": "2023-24", "page": 24, "offset": 16, "source": "Chart 1.10: Complaint Conversion Ratio",
     "groups": ["Public Sector Banks", "Private Sector Banks", "Foreign Banks",
                "Small Finance Banks", "Payments Banks"],
     "years": ["2021-22", "2022-23", "2023-24"]},
    {"report": "2024-25", "page": 25, "offset": 16, "source": "Chart 1.12: Complaint Conversion Ratio",
     "groups": ["Public Sector Banks", "Private Sector Banks", "Foreign Banks",
                "Small Finance Banks", "Payments Banks"],
     "years": ["2022-23", "2023-24", "2024-25"]},
]

VALUE_CHARS = set("0123456789.%")
LABEL = re.compile(r"^\d+\.\d{2}%$")


def chart_labels(page):
    """Return [(value_text, x0, bottom)] for the value labels in the chart, left to right."""
    # If the chart has a y-axis (0.00% ... 16.00%), ignore everything left of it,
    # so the axis ticks are not read as labels. Some charts have no y-axis.
    axis = [w for w in page.extract_words() if re.fullmatch(r"\d+\.00%", w["text"])]
    x_min = max(w["x1"] for w in axis) + 3 if axis else 0

    # Lines that contain letters are titles, legends or body text, not value labels.
    letter_lines = {round(c["top"]) for c in page.chars if c["text"].isalpha()}
    chars = [c for c in page.chars
             if c["text"] in VALUE_CHARS and c["x0"] > x_min
             and round(c["top"]) not in letter_lines]

    # Group characters into columns by x position...
    columns = []
    for c in sorted(chars, key=lambda c: c["x0"]):
        if columns and abs(c["x0"] - columns[-1][-1]["x0"]) < 2.5:
            columns[-1].append(c)
        else:
            columns.append([c])

    # ...and split a column where there is a vertical gap, so two numbers that
    # happen to sit at the same x in different places are not joined.
    labels = []
    for col in columns:
        col.sort(key=lambda c: c["top"])
        runs = [[col[0]]]
        for c in col[1:]:
            if c["top"] - runs[-1][-1]["bottom"] > 4:
                runs.append([c])
            else:
                runs[-1].append(c)
        for run in runs:
            text = "".join(c["text"] for c in run)
            if text.startswith("%"):
                text = text[::-1]
            if LABEL.match(text):
                labels.append((text, run[0]["x0"], max(c["bottom"] for c in run)))
    return sorted(labels, key=lambda l: l[1])


def main():
    rows = []
    for spec in CHARTS:
        with pdfplumber.open(Path(f"data/raw_pdfs/ombudsman_{spec['report']}.pdf")) as pdf:
            labels = chart_labels(pdf.pages[spec["page"] - 1])
        n_years = len(spec["years"])
        expected = len(spec["groups"]) * n_years
        if len(labels) != expected:
            raise ValueError(f"{spec['report']}: found {len(labels)} labels, expected {expected}")
        for k, (text, _x, bottom) in enumerate(labels):
            rows.append({
                "report": spec["report"],
                "year": spec["years"][k % n_years],
                "bank_group_as_printed": spec["groups"][k // n_years],
                "conversion_ratio_pct": float(text.rstrip("%")),
                "label_bottom": round(bottom, 1),
                "source_table": spec["source"],
                "source_page_pdf": spec["page"],
                "source_page_printed": spec["page"] - spec["offset"],
            })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {OUT}")


if __name__ == "__main__":
    main()
