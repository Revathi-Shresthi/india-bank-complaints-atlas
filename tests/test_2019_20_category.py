"""Validation tests for the category tables of the RBI Ombudsman
Annual Report 2019-20: Table 2.2 (BOS), Table 3.4 (NBFCs), Table 4.5 (OSDT).

Run the extraction first, then:   .venv\\Scripts\\python -m pytest

STATED numbers were typed by hand from OTHER tables in the report.
"""
import re
from pathlib import Path

import pandas as pd
import pytest

CSV = Path("data/extracted/2019-20_category.csv")

STATED_TOTAL = {
    # Table 2.5 "Comparative position of disposal of complaints by OBOs",
    # row "Received during the year", printed p16 / PDF p33.
    "Banks": {"2017-18": 163_590, "2018-19": 195_901, "2019-20": 308_630},
    # Table 3.6 "Position of customer complaints handled by ONBFCOs",
    # row "Complaints received", printed p29 / PDF p46.
    # (2019-20 also in Table 3.3, PDF p44: 19,432.)
    "NBFCs": {"2017-18": 675, "2018-19": 3_991, "2019-20": 19_432},
    # Table 4.6 "Comparative position of disposal of complaints by OODTs",
    # row "Received during the year", printed p37 / PDF p54.
    "OSDT": {"2019-20": 2_481},
}
ROWS_PER_YEAR = {"Banks": 17, "NBFCs": 13, "OSDT": 8}  # categories + Total


@pytest.fixture(scope="module")
def df():
    assert CSV.exists(), f"{CSV} not found: run src/extract_2019_20_category.py first"
    return pd.read_csv(CSV)


CASES = [(g, y) for g, years in STATED_TOTAL.items() for y in years]


def test_row_counts(df):
    for group, n in ROWS_PER_YEAR.items():
        for year in STATED_TOTAL[group]:
            assert len(df[(df.entity_group == group) & (df.year == year)]) == n, (group, year)


def test_no_missing_counts(df):
    assert df.complaints.notna().all()


@pytest.mark.parametrize("group,year", CASES)
def test_categories_add_up_to_total(df, group, year):
    part = df[(df.entity_group == group) & (df.year == year)]
    assert part[~part.is_group_total].complaints.sum() == part[part.is_group_total].complaints.item()


@pytest.mark.parametrize("group,year", CASES)
def test_total_matches_stated(df, group, year):
    total = df[(df.entity_group == group) & (df.year == year) & df.is_group_total].complaints.item()
    assert total == STATED_TOTAL[group][year]


def test_stored_percentages_match_counts(df):
    cats = df[~df.is_group_total & df.share_of_group_pct.notna()]
    assert len(cats) > 0
    for _, row in cats.iterrows():
        recomputed = 100 * row.complaints / STATED_TOTAL[row.entity_group][row.year]
        assert abs(recomputed - row.share_of_group_pct) < 0.01, row.to_dict()


def test_nbfc_wrong_percentages_dropped_and_explained(df):
    # 2017-18 and 2018-19 NBFC % were printed as count / 19,432.
    # Check that claim for every row, and that we did not store them.
    old = df[(df.entity_group == "NBFCs") & (df.year != "2019-20") & ~df.is_group_total]
    assert old.share_of_group_pct.isna().all()
    for _, row in old.iterrows():
        printed = float(re.search(r"printed ([\d.]+)%", row.note).group(1))
        assert abs(100 * row.complaints / 19_432 - printed) < 0.01, row.to_dict()
