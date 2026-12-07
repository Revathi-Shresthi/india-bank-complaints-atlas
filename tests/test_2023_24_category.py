"""Validation tests for Appendix 1.6 (category-wise receipt of complaints),
RBI Ombudsman Annual Report 2023-24.

Run the extraction first, then:   .venv\\Scripts\\python -m pytest

STATED numbers were typed by hand from the report, with their page.
"""
from pathlib import Path

import pandas as pd
import pytest

CSV = Path("data/extracted/2023-24_appendix_1_6_category.csv")

# Total complaints received at ORBIOs.
# Source: Table 1.1 "Total receipt of complaints under the RB-IOS", row "ORBIOs",
# printed p2 / PDF p18. Same totals in Appendix 1.4, printed p20 / PDF p36.
STATED_TOTAL = {"2021-22": 304_496, "2022-23": 234_690, "2023-24": 293_924}

# Footnote under Appendix 1.6 (printed p22 / PDF p38):
# "657 complaints pertain to entities not covered under (RB-IOs) 2021."
STATED_NOT_COVERED_2023_24 = 657

# Appendix 1.4, row "Others" (printed p20 / PDF p36).
STATED_OTHERS = {"2021-22": 11_091, "2022-23": 488, "2023-24": 664}

YEARS = ["2021-22", "2022-23", "2023-24"]
GROUPS = ["Banks", "NBFCs", "PSOs/PSPs", "CICs"]


@pytest.fixture(scope="module")
def df():
    assert CSV.exists(), f"{CSV} not found: run src/extract_2023_24_category.py first"
    return pd.read_csv(CSV)


def test_row_count(df):
    # 17 category rows + 4 group totals = 21 rows per year, 3 years.
    assert len(df) == 63
    assert df.groupby("year").size().to_dict() == {y: 21 for y in YEARS}


def test_cics_not_applicable_in_2021_22(df):
    # CICs joined the scheme on 1 Sep 2022: the report prints "-" for 2021-22.
    # Those must be EMPTY (not applicable), never 0.
    cic = df[(df.entity_group == "CICs") & (df.year == "2021-22")]
    assert len(cic) == 4
    assert cic.complaints.isna().all()
    assert cic.note.str.contains("not applicable").all()
    # ...and nothing else in the table is empty.
    others = df.drop(cic.index)
    assert others.complaints.notna().all()


def test_every_2021_22_row_carries_scheme_change_note(df):
    rows = df[df.year == "2021-22"]
    assert rows.note.str.contains("not strictly comparable").all()
    assert df[df.year != "2021-22"].note.isna().all()


@pytest.mark.parametrize("year", YEARS)
@pytest.mark.parametrize("group", GROUPS)
def test_categories_add_up_to_group_total(df, year, group):
    part = df[(df.year == year) & (df.entity_group == group)]
    if part.complaints.isna().all():
        pytest.skip(f"{group} not applicable in {year}")
    categories_sum = part[~part.is_group_total].complaints.sum()
    printed_total = part[part.is_group_total].complaints.item()
    assert categories_sum == printed_total


def test_percentages_match_counts(df):
    cats = df[~df.is_group_total & df.complaints.notna()]
    assert cats.share_of_group_pct.notna().all(), "a category row has no % value"
    totals = df[df.is_group_total].set_index(["year", "entity_group"]).complaints
    for _, row in cats.iterrows():
        recomputed = 100 * row.complaints / totals[(row.year, row.entity_group)]
        assert abs(recomputed - row.share_of_group_pct) < 0.01, row.to_dict()


def test_2023_24_matches_stated_total(df):
    # Main check: group totals + 657 footnote complaints = stated 2,93,924.
    groups_sum = df[(df.year == "2023-24") & df.is_group_total].complaints.sum()
    assert groups_sum + STATED_NOT_COVERED_2023_24 == STATED_TOTAL["2023-24"]


def test_2021_22_matches_stated_total_exactly(df):
    # 2021-22 has no "not covered" footnote, and its groups add up to the
    # stated total exactly. (Appendix 1.4 splits the same 3,04,496 differently:
    # see docs/data_issues.md.)
    groups_sum = df[(df.year == "2021-22") & df.is_group_total].complaints.sum()
    assert groups_sum == STATED_TOTAL["2021-22"]


@pytest.mark.parametrize("year", YEARS)
def test_gap_to_stated_total_is_explained(df, year):
    groups_sum = df[(df.year == year) & df.is_group_total].complaints.sum()
    gap = STATED_TOTAL[year] - groups_sum
    assert 0 <= gap <= STATED_OTHERS[year]
