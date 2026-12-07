"""Validation tests for the category tables of the RBI Ombudsman
Annual Report 2020-21: Table 2.2 (BOS), Table 3.2 (NBFCs), Table 4.4 (OSDT).

Run the extraction first, then:   .venv\\Scripts\\python -m pytest

STATED numbers were typed by hand from OTHER places in the report.
"""
from pathlib import Path

import pandas as pd
import pytest

CSV = Path("data/extracted/2020-21_category.csv")
APR_MAR, JUL_MAR = "2020-21 (Apr-Mar)", "2020-21 (Jul-Mar)"

STATED_TOTAL = {
    # BOS. 2019-20 and Jul-Mar: Table 2.5, printed p11 / PDF p31.
    # Apr-Mar: para 2.1, printed p3 / PDF p23 ("...was 3,41,747").
    "Banks": {"2019-20": 308_630, APR_MAR: 341_747, JUL_MAR: 273_204},
    # NBFCs. 2019-20 and Jul-Mar: Table 3.4, printed p20 / PDF p40.
    # Apr-Mar: para 3.1, printed p16 / PDF p36 ("...was 36,951").
    "NBFCs": {"2019-20": 19_432, APR_MAR: 36_951, JUL_MAR: 26_957},
    # OSDT. Table 4.1 "Number of complaints received by OODTs",
    # printed p23 / PDF p43.
    "OSDT": {"2019-20": 2_481, APR_MAR: 3_594, JUL_MAR: 2_946},
}
ROWS_PER_COLUMN = {"Banks": 17, "NBFCs": 13, "OSDT": 8}  # categories + Total
CASES = [(g, y) for g, years in STATED_TOTAL.items() for y in years]


@pytest.fixture(scope="module")
def df():
    assert CSV.exists(), f"{CSV} not found: run src/extract_2020_21_category.py first"
    return pd.read_csv(CSV)


def test_row_counts(df):
    for (group, year) in CASES:
        assert len(df[(df.entity_group == group) & (df.year == year)]) == ROWS_PER_COLUMN[group]


def test_no_missing_values(df):
    assert df.complaints.notna().all()
    assert df[~df.is_group_total].share_of_group_pct.notna().all()


@pytest.mark.parametrize("group,year", CASES)
def test_categories_add_up_to_total(df, group, year):
    part = df[(df.entity_group == group) & (df.year == year)]
    assert part[~part.is_group_total].complaints.sum() == part[part.is_group_total].complaints.item()


@pytest.mark.parametrize("group,year", CASES)
def test_total_matches_stated(df, group, year):
    total = df[(df.entity_group == group) & (df.year == year) & df.is_group_total].complaints.item()
    assert total == STATED_TOTAL[group][year]


def test_percentages_match_counts(df):
    cats = df[~df.is_group_total]
    for _, row in cats.iterrows():
        recomputed = 100 * row.complaints / STATED_TOTAL[row.entity_group][row.year]
        assert abs(recomputed - row.share_of_group_pct) < 0.01, row.to_dict()


@pytest.mark.parametrize("group", STATED_TOTAL)
def test_jul_mar_is_part_of_apr_mar(df, group):
    # Jul-Mar (9 months) lies inside Apr-Mar (12 months), so for every
    # category the Jul-Mar count cannot be bigger than the Apr-Mar count.
    part = df[df.entity_group == group].pivot(
        index="category_as_printed", columns="year", values="complaints")
    assert (part[JUL_MAR] <= part[APR_MAR]).all()


def test_every_row_explains_its_period(df):
    assert df[df.year == APR_MAR].note.str.contains("overlaps 2019-20").all()
    assert df[df.year == JUL_MAR].note.str.contains("9 months").all()
