"""Small helpers shared by every extraction script.

Keep this file tiny: each function should be easy to explain in one sentence.
"""
import re

import pdfplumber


def parse_indian_number(text, dash_means_zero=True):
    """Turn an Indian-format number string into an int.

    RBI writes numbers in the Indian style: 2,96,321 means 296321.
    A dash ("-") usually means zero. But sometimes it means "not applicable"
    (e.g. a group that did not exist that year). Then pass
    dash_means_zero=False, and you get None (an empty cell in the CSV).
    """
    text = text.strip()
    if text in ("-", "–"):
        return 0 if dash_means_zero else None
    return int(text.replace(",", ""))


def parse_pct(text):
    """Turn "20.13%" into 20.13. A dash gives None (empty in the CSV)."""
    text = text.strip()
    if text in ("-", "–"):
        return None
    return float(text.rstrip("%"))


def page_lines(pdf_path, page_numbers):
    """Return the text lines of the given PDF pages, as (page_number, line) pairs.

    page_numbers are PDF page numbers counted from 1 (what a PDF viewer shows),
    NOT the page numbers printed at the bottom of the report.
    """
    out = []
    with pdfplumber.open(pdf_path) as pdf:
        for n in page_numbers:
            text = pdf.pages[n - 1].extract_text() or ""
            for line in text.splitlines():
                out.append((n, line.strip()))
    return out


# One number made of digits/commas, or a dash.
NUM = r"([\d,]+|-)"
# One percentage like "20.13%", or a dash.
PCT = r"([\d.]+%|-)"

# A label followed by three counts, e.g. "Loans and advances 39,579 54,336 52,427"
COUNT_ROW = re.compile(rf"^(.+?)\s+{NUM}\s+{NUM}\s+{NUM}$")

# Three counts and nothing else, e.g. "39,388 39,855 54,364"
COUNTS_ONLY = re.compile(rf"^{NUM}\s+{NUM}\s+{NUM}$")

# Three percentages, e.g. "20.13% 22.47% 21.70%" or "- 72.57% 82.66%"
PCT_ROW = re.compile(rf"^{PCT}\s+{PCT}\s+{PCT}$")

# Every extracted category table has exactly these columns, in this order,
# so CSVs from different years can be stacked together later.
CATEGORY_COLUMNS = [
    "report", "year", "entity_group", "category_as_printed", "is_group_total",
    "complaints", "share_of_group_pct", "note",
    "source_table", "source_page_pdf", "source_page_printed",
]


# ---------------------------------------------------------------------------
# Reading "grid" tables (used for 2019-20).
#
# pdfplumber's table finder gives each table as a list of rows, and each row as
# a list of cells. In these RBI tables one category is spread over several rows:
#     ['Delay in release of securities/', '', '', '7', '', '', '72', '', '', '268']
#     ['documents', None, '0.04%', None, None, '0.37%', None, None, '1.38%', None]
# parse_grid() reads the rows in order and puts each category back together.
# ---------------------------------------------------------------------------
IS_COUNT = re.compile(r"^([\d,]+|-)$")
IS_PCT = re.compile(r"^([\d.]+%|-%?)$")


def join_label(a, b):
    """Join two pieces of a wrapped label. "non-" + "issuance" -> "non-issuance"."""
    if not a:
        return b
    return a + b if a.endswith("-") and not a.endswith(" -") else a + " " + b


def parse_grid(rows, n_years, skip_words=()):
    """Turn table rows into a list of {label, counts, pcts} dicts, one per category.

    Rules, applied to each row:
      * Split the row's non-empty cells into counts ("1,614"), percentages
        ("8.31%") and text (everything else).
      * A row with n_years counts starts a NEW category. Its text, if any,
        is the start of the label.
      * Text in a row without counts continues the current category's label
        (a wrapped name), unless no category has started yet (column headings).
      * Percentages go to the current category.
      * Rows containing any of skip_words (repeated column headings) are skipped.
      * Reading stops after the "Total" row.
    """
    entries = []
    current = None
    for row in rows:
        cells = [c.strip() for c in row if c and c.strip()]
        if any(w in c for c in cells for w in skip_words):
            continue
        counts = [c for c in cells if IS_COUNT.match(c)]
        pcts = [c for c in cells if IS_PCT.match(c)]
        text = " ".join(" ".join(c.split()) for c in cells
                        if not IS_COUNT.match(c) and not IS_PCT.match(c))
        if len(counts) == n_years:
            current = {"label": text, "counts": counts, "pcts": []}
            entries.append(current)
        elif current is not None and text:
            current["label"] = join_label(current["label"], text)
        if current is not None and len(pcts) == n_years:
            current["pcts"] = pcts
        if current is not None and current["label"] == "Total":
            break
    return entries


# ---------------------------------------------------------------------------
# Reading text tables with wrapped labels (used for 2020-21).
#
# Each category starts with a line "label count count count". The label may
# continue on later lines, and the percentages line may carry part of the label:
#     Non-observance of RBI 3,607 6,114 2,999
#     directions 18.56% 16.55% 11.13%
# parse_text_table() puts each category back together.
# ---------------------------------------------------------------------------
def parse_text_table(lines, n_years, skip_line=lambda line: False):
    """Turn text lines into a list of {label, counts, pcts, page} dicts.

    lines: (page_number, line) pairs, starting just after the table title.
    Rules, applied to each line:
      * Lines where skip_line(line) is True are ignored (repeated headings),
        and so are lines that are just a number (page numbers).
      * "label n n n" starts a NEW category.
      * "[text] p% p% p%" gives the percentages; any text before them
        continues the label.
      * Any other line continues the current category's label.
      * Reading stops after the "Total" line.
    """
    count_row = re.compile(rf"^(.+?)" + rf"\s+{NUM}" * n_years + "$")
    pct_row = re.compile(r"^(.*?)\s*" + r"\s+".join([PCT] * n_years) + "$")
    entries, current = [], None
    for page, line in lines:
        if not line or skip_line(line) or re.fullmatch(r"\d+", line):
            continue
        m = count_row.match(line)
        if m:
            current = {"label": m.group(1), "counts": list(m.groups()[1:]),
                       "pcts": [], "page": page}
            entries.append(current)
            if current["label"] == "Total":
                break
            continue
        if current is None:
            continue  # above the first row: column headings
        m = pct_row.match(line)
        if m:
            current["pcts"] = list(m.groups()[1:])
            if m.group(1):
                current["label"] = join_label(current["label"], m.group(1))
        else:
            current["label"] = join_label(current["label"], line)
    return entries


# ---------------------------------------------------------------------------
# Reading tables where the table finder gives one row per category (2021-22).
#
#     ['Delay in release of securities/\ndocuments', '268', '417', '282']
#     [None, '1.38%', '1.13%', '1.38%']
# The whole label is in one cell (wrapped lines joined by "\n"), the counts
# are in the other cells, and the next row holds the percentages.
# ---------------------------------------------------------------------------
def parse_cell_rows(rows, sections=None, pages=None):
    """Turn table-finder rows into {label, counts, pcts, section} dicts.

    sections: optional {heading text: group name}. A row whose first cell is
    one of these headings switches the current group (e.g. "Complaints
    against banks" -> "Banks").
    pages: optional list, the PDF page of each row (same order as rows),
    so each category can record the page its counts are on.
    Blank cells are ignored. Header rows (no counts and no percentages) are
    ignored. A trailing "*" on a number (footnote mark) is dropped.
    """
    sections = sections or {}
    entries, section = [], None
    for i, row in enumerate(rows):
        # Keep only non-blank cells: some tables have empty padding columns.
        cells = [c.strip() for c in row if c and c.strip()]
        if not cells:
            continue
        if cells[0] in sections:
            section = sections[cells[0]]
            continue
        if IS_COUNT.match(cells[0].rstrip("*")) or IS_PCT.match(cells[0]):
            first, values = "", cells          # no label in this row
        else:
            first, values = cells[0], cells[1:]
        values = [v.rstrip("*") for v in values]
        if first and values and all(IS_COUNT.match(v) for v in values):
            label = ""
            for piece in first.split("\n"):
                label = join_label(label, piece.strip())
            entries.append({"label": label, "counts": values, "pcts": [],
                            "section": section, "page": pages[i] if pages else None})
        elif values and entries and all(IS_PCT.match(v) for v in values):
            entries[-1]["pcts"] = values
    return entries
