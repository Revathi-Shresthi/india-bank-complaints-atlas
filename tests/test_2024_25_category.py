"""Validation tests for Appendix 1.6 (category-wise receipt of complaints),
RBI Ombudsman Annual Report 2024-25.

Run the extraction first, then:   .venv\\Scripts\\python -m pytest

The STATED numbers below were typed by hand from the report, with the page
they come from. They are an independent check: if the extraction misreads
any number, at least one of these tests fails.
"""
from pathlib import Path

import pandas as pd
import pytest

CSV = Path("data/extracted/2024-25_appendix_1_6_category.csv")

# Total complaints received at ORBIOs, per year.
# Source: Table 1.1 "Total receipt of complaints under the RB-IOS",
# row "Total complaints received by ORBIOs (I=G+H)", printed p2 / PDF p18.
# The same totals appear in Appendix 1.4, printed p22 / PDF p38.
STATED_TOTAL = {"2022-23": 234_690, "2023-24": 293_924, "2024-25": 296_321}

# Footnote under Appendix 1.6 (printed p25 / PDF p41):
# "654 complaints pertain to entities not covered under RB-IOS, 2021."
# These are left out of Appendix 1.6's entity groups.
STATED_NOT_COVERED_2024_25 = 654

# Appendix 1.4, row "Others*" (printed p22 / PDF p38): complaints against
# entities outside the four groups (includes Local Area Banks).
STATED_OTHERS = {"2022-23": 488, "2023-24": 664, "2024-25": 664}

YEARS = ["2022-23", "2023-24", "2024-25"]
GROUPS = ["Banks", "NBFCs", "NBPSPs", "CICs"]


@pytest.fixture(scope="module")
def df():
    assert CSV.exists(), f"{CSV} not found: run src/extract_2024_25_category.py first"
    return pd.read_csv(CSV)


def test_row_count(df):
    # 18 category rows + 4 group totals = 22 rows per year, 3 years.
    assert len(df) == 66
    assert df.groupby("year").size().to_dict() == {y: 22 for y in YEARS}


def test_every_group_has_one_total_per_year(df):
    totals = df[df.is_group_total]
    assert sorted(totals.entity_group.unique()) == sorted(GROUPS)
    assert len(totals) == len(GROUPS) * len(YEARS)


@pytest.mark.parametrize("year", YEARS)
@pytest.mark.parametrize("group", GROUPS)
def test_categories_add_up_to_group_total(df, year, group):
    part = df[(df.year == year) & (df.entity_group == group)]
    categories_sum = part[~part.is_group_total].complaints.sum()
    printed_total = part[part.is_group_total].complaints.item()
    assert categories_sum == printed_total


def test_percentages_match_counts(df):
    # Each share % printed under a count should equal count / group total.
    cats = df[~df.is_group_total]
    assert cats.share_of_group_pct.notna().all(), "a category row has no % value"
    totals = df[df.is_group_total].set_index(["year", "entity_group"]).complaints
    for _, row in cats.iterrows():
        total = totals[(row.year, row.entity_group)]
        recomputed = 100 * row.complaints / total
        # RBI rounds to 2 decimals, so allow a small difference.
        assert abs(recomputed - row.share_of_group_pct) < 0.01, row.to_dict()


def test_2024_25_matches_stated_total(df):
    # The main check: four group totals + the 654 footnote complaints
    # must equal the report's stated total of 2,96,321 exactly.
    groups_sum = df[(df.year == "2024-25") & df.is_group_total].complaints.sum()
    assert groups_sum + STATED_NOT_COVERED_2024_25 == STATED_TOTAL["2024-25"]


@pytest.mark.parametrize("year", YEARS)
def test_gap_to_stated_total_is_explained(df, year):
    # For every year, stated total minus the four groups is the complaints
    # against "other" entities. It cannot be negative, and it cannot be
    # larger than Appendix 1.4's "Others" row.
    groups_sum = df[(df.year == year) & df.is_group_total].complaints.sum()
    gap = STATED_TOTAL[year] - groups_sum
    assert 0 <= gap <= STATED_OTHERS[year]
