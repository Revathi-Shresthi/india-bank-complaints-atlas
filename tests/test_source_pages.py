"""Every number must trace back to a report, table and page (a project rule).

This test opens each PDF page cited in data/extracted/*.csv and checks that
the printed page number we store equals the page number printed in that
page's footer. It exists because the 2021-22 report's own contents list is one
page off, which first made us store wrong printed page numbers for that report.
"""
import glob
import re
from pathlib import Path

import pandas as pd
import pdfplumber
import pytest


def footer_number(page):
    """The last line on the page that is just a 1-3 digit number."""
    lines = [l.strip() for l in (page.extract_text() or "").splitlines()]
    numbers = [l for l in lines if re.fullmatch(r"\d{1,3}", l)]
    return int(numbers[-1]) if numbers else None


def cited_pages():
    files = sorted(glob.glob("data/extracted/*.csv"))
    d = pd.concat(pd.read_csv(f) for f in files)
    pairs = d[["report", "source_page_pdf", "source_page_printed"]].drop_duplicates()
    return [tuple(r) for r in pairs.itertuples(index=False)]


@pytest.mark.parametrize("report,page_pdf,page_printed", cited_pages())
def test_printed_page_matches_footer(report, page_pdf, page_printed):
    pdf_path = Path(f"data/raw_pdfs/ombudsman_{report}.pdf")
    if not pdf_path.exists():
        pytest.skip(f"{pdf_path} not downloaded")
    with pdfplumber.open(pdf_path) as pdf:
        assert footer_number(pdf.pages[page_pdf - 1]) == page_printed
