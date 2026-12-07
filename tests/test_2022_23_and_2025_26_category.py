"""Validation tests for the category tables of the RBI Ombudsman Annual
Reports 2022-23 (Table 1.5) and 2025-26 (Appendix 1.5).

Run the extractions first, then:   .venv\\Scripts\\python -m pytest

STATED numbers were typed by hand from OTHER tables in each report.
"""
from pathlib import Path

import pandas as pd
import pytest

R2223 = Path("data/extracted/2022-23_category.csv")
R2526 = Path("data/extracted/2025-26_category.csv")

# 2022-23 report, Table 1.1 "Total receipt of complaints under the Ombudsman
# framework", row "Sub Total", printed p3 / PDF p16.
STATED_2223 = {"2020-21 (Apr-Mar)": 382_292, "2021-22": 304_496, "2022-23": 234_690}
# 2022-23 has no "not covered" footnote in this report. The gap of 488 equals
# the "Others" row for 2022-23 in the 2024-25 report's Appendix 1.4 (PDF p38).
GAP_2223 = {"2020-21 (Apr-Mar)": 0, "2021-22": 0, "2022-23": 488}

# 2025-26 report, Table 1.1 "Receipt of complaints at ORBIOs", row "Total
# Complaints received by ORBIOs", printed p2 / PDF p16.
STATED_2526 = {"2023-24": 293_924, "2024-25": 296_321, "2025-26": 367_855}
# Footnote under Appendix 1.5 (printed p20 / PDF p34): "767 complaints pertain
# to entities not covered under RB-IOS, 2021." Earlier years: from the
# 2023-24 and 2024-25 reports' footnotes (657 and 654).
NOT_COVERED_2526 = {"2023-24": 657, "2024-25": 654, "2025-26": 767}


def load(path, script):
    assert path.exists(), f"{path} not found: run src/{script} first"
    return pd.read_csv(path)


@pytest.fixture(scope="module")
def d2223():
    return load(R2223, "extract_2022_23_category.py")


@pytest.fixture(scope="module")
def d2526():
    return load(R2526, "extract_2025_26_category.py")


def check_sums_and_percentages(df):
    cats = df[~df.is_group_total & df.complaints.notna()]
    totals = df[df.is_group_total].set_index(["year", "entity_group"]).complaints
    for (year, group), part in cats.groupby(["year", "entity_group"]):
        assert part.complaints.sum() == totals[(year, group)], (year, group)
    assert cats.share_of_group_pct.notna().all()
    for _, row in cats.iterrows():
        recomputed = 100 * row.complaints / totals[(row.year, row.entity_group)]
        assert abs(recomputed - row.share_of_group_pct) < 0.01, row.to_dict()


# ---------------------------- 2022-23 report ------------------------------
def test_2223_row_count(d2223):
    # Banks 10+1, NBFCs 2+1, PSOs/PSPs 2+1, CICs 3+1 = 21 rows, 3 years.
    assert d2223.groupby("year").size().to_dict() == {y: 21 for y in STATED_2223}


def test_2223_sums_and_percentages(d2223):
    check_sums_and_percentages(d2223)


def test_2223_cics_not_applicable_before_2022_23(d2223):
    blank = d2223[d2223.complaints.isna()]
    assert set(blank.entity_group) == {"CICs"}
    assert set(blank.year) == {"2020-21 (Apr-Mar)", "2021-22"}
    assert len(blank) == 8
    assert blank.note.str.contains("not applicable").all()


@pytest.mark.parametrize("year", STATED_2223)
def test_2223_groups_match_table_1_1(d2223, year):
    groups = d2223[(d2223.year == year) & d2223.is_group_total].complaints.sum()
    assert STATED_2223[year] - groups == GAP_2223[year]


# ---------------------------- 2025-26 report ------------------------------
def test_2526_row_count(d2526):
    assert d2526.groupby("year").size().to_dict() == {y: 22 for y in STATED_2526}


def test_2526_sums_and_percentages(d2526):
    check_sums_and_percentages(d2526)


@pytest.mark.parametrize("year", STATED_2526)
def test_2526_groups_plus_not_covered_match_table_1_1(d2526, year):
    groups = d2526[(d2526.year == year) & d2526.is_group_total].complaints.sum()
    assert groups + NOT_COVERED_2526[year] == STATED_2526[year]
