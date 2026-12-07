"""Tests for data/clean/category_complaints.csv (the tidy category table).

Build it first:   .venv\\Scripts\\python src\\build_tidy_category.py

PRINTED_GROUP_TOTALS were typed by hand from RBI's printed group totals in the
source table chosen for each year. If extraction, mapping or stacking loses or
double-counts anything, the sums will not match.
"""
from pathlib import Path

import pandas as pd
import pytest

TIDY = Path("data/clean/category_complaints.csv")
YEARS = ["2018-19", "2019-20", "2020-21", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]

PRINTED_GROUP_TOTALS = {
    # Banks: 2018-19 Table 1 p18; 2019-20 Table 2.2 p28; 2020-21 Table 2.2 p28 (Apr-Mar);
    # 2021-22 App 1.1 p81; 2022-23 Table 1.5 p22; 2023-24 App 1.6 p38;
    # 2024-25 App 1.6 p40; 2025-26 App 1.5 p33 (all PDF pages of that year's report)
    "Banks": [195_901, 308_630, 341_747, 268_085, 196_635, 241_831, 241_601, 291_239],
    "NBFCs": [3_991, 19_432, 36_951, 33_314, 33_072, 42_699, 43_864, 62_962],
    # Payment system participants: OSDT (2019-20, 2020-21), NBPSPs/PSOs/PSPs later
    "Payment system participants": [None, 2_481, 3_594, 3_097, 3_456, 4_890, 5_617, 7_373],
    "Credit Information Companies": [None, None, None, None, 1_039, 3_847, 4_585, 5_514],
}

ALLOWED_FLAGS_START = ("comparable", "not comparable:", "no previous year")


@pytest.fixture(scope="module")
def tidy():
    assert TIDY.exists(), "run src/build_tidy_category.py first"
    return pd.read_csv(TIDY)


def test_shape_and_keys(tidy):
    assert len(tidy) == 122
    assert not tidy.duplicated(["year", "entity_group", "dimension_value"]).any()
    assert sorted(tidy.year.unique()) == YEARS
    assert tidy.value.notna().all() and (tidy.value >= 0).all()


def test_every_row_traces_to_a_source(tidy):
    for col in ["source_report", "source_table", "source_page", "printed_categories"]:
        assert tidy[col].notna().all(), col
    # Each year comes from its own report.
    assert (tidy.source_report == tidy.year).all()


@pytest.mark.parametrize("group", PRINTED_GROUP_TOTALS)
def test_categories_add_up_to_printed_group_totals(tidy, group):
    sums = tidy[tidy.entity_group == group].groupby("year").value.sum()
    for year, printed in zip(YEARS, PRINTED_GROUP_TOTALS[group]):
        if printed is None:
            assert year not in sums.index, f"{group} should have no data in {year}"
        else:
            assert sums[year] == printed, (group, year)


def test_hand_checked_values(tidy):
    def v(year, group, cat):
        return tidy[(tidy.year == year) & (tidy.entity_group == group)
                    & (tidy.dimension_value == cat)].value.item()
    # 2018-19 report Table 1 (PDF p18): the 7 conduct-based grounds added by hand:
    # 37,557 + 13,332 + 8,391 + 5,981 + 629 + 28,330 + 6,508
    assert v("2018-19", "Banks", "Other products and services") == 100_728
    # 2024-25 report Appendix 1.6 (PDF p40): Credit Cards, banks
    assert v("2024-25", "Banks", "Credit cards") == 41_457
    # 2021-22: RBI's own merged figure in the 2023-24 report, Appendix 1.6
    assert v("2021-22", "Banks", "Other products and services") == 103_075


def test_comparability_flags(tidy):
    assert tidy.vs_previous_year.str.startswith(ALLOWED_FLAGS_START).all()
    # Years whose comparison with the previous year crosses a break.
    for year in ["2020-21", "2021-22", "2022-23"]:
        rows = tidy[(tidy.year == year) & ~tidy.vs_previous_year.str.startswith("no previous")]
        assert rows.vs_previous_year.str.startswith("not comparable").all(), year
    # Same-scheme years are comparable (except CICs' first full year).
    later = tidy[tidy.year.isin(["2024-25", "2025-26"])]
    assert (later.vs_previous_year == "comparable").all()
