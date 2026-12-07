"""Validation tests for the category tables of the RBI Ombudsman
Annual Report 2021-22 (the scheme-change year).

Tables: Appendix 1.1 (full year, all schemes), Table 2.4 (BOS, Apr 1-Nov 11),
Table 3.3 (OSNBFC, Apr 1-Nov 11), Table 4.4 (OSDT, Apr 1-Nov 11),
Table 5.1 (RB-IOS, Nov 12-Mar 31).

Run the extraction first, then:   .venv\\Scripts\\python -m pytest
"""
from pathlib import Path

import pandas as pd
import pytest

CSV = Path("data/extracted/2021-22_category.csv")
PRE, POST, APR_MAR = "2021-22 (Apr 1-Nov 11)", "2021-22 (Nov 12-Mar 31)", "2020-21 (Apr-Mar)"

APP, T24, T33, T44, T51 = "Appendix 1.1", "Table 2.4", "Table 3.3", "Table 4.4", "Table 5.1"

# Table 1.1 "Total receipt of complaints under the Ombudsman Schemes during
# past three years", printed p3 / PDF p23. Typed by hand.
STATED = {
    "BOS": {"2019-20": 308_630, APR_MAR: 341_747, PRE: 209_196},
    "OSNBFC": {"2019-20": 19_432, APR_MAR: 36_951, PRE: 20_439},
    "ODT": {"2019-20": 2_481, APR_MAR: 3_594, PRE: 2_281},
    "RB-IOS": {POST: 72_580},
    "Sub Total": {"2019-20": 330_543, APR_MAR: 382_292, "2021-22": 304_496},
}
# Which extracted table holds each scheme's figures.
SCHEME_TABLE = {"BOS": T24, "OSNBFC": T33, "ODT": T44, "RB-IOS": T51}

# Found by this extraction (see docs/data_issues.md, item 19): categories where
# the FULL-YEAR figure in Appendix 1.1 is SMALLER than the Apr 1-Nov 11 figure
# in the scheme's own table. If this list changes, the extraction changed.
FULL_YEAR_SMALLER_THAN_PART = {
    ("Banks", "Non-observance of FPC"),
    ("Banks", "Failure to meet commitments"),
    ("Banks", "Levy of charges without prior notice"),
    ("Banks", "Non-adherence to BCSBI Codes"),
    ("Banks", "DSAs and recovery agents"),
    ("Banks", "Out of purview of BOS"),
    ("NBFCs", "Not covered under Clause 8 of the Scheme"),
    ("NBPSPs", "Fund Transfers/ UPI/ BBPS/ Bharat QR Code"),
    ("NBPSPs", "Prepaid Payment Instruments (PPI)"),
    ("NBPSPs", "Non-reversal of Funds due to Wrong Beneficiary Transfer by System Participant"),
    ("NBPSPs", "Violation of RBI Directives in relation to Fees/Charges"),
    ("NBPSPs", "Out of Subject"),
}


@pytest.fixture(scope="module")
def df():
    assert CSV.exists(), f"{CSV} not found: run src/extract_2021_22_category.py first"
    d = pd.read_csv(CSV)
    d["table"] = d.source_table.str.split(":").str[0]
    return d


def total(df, table, year, group=None):
    part = df[(df.table == table) & (df.year == year) & df.is_group_total]
    if group:
        part = part[part.entity_group == group]
    return part.complaints.item() if len(part) == 1 else part


def test_row_counts(df):
    assert df.groupby("table").size().to_dict() == {
        APP: 39 * 3, T24: 17 * 3, T33: 13 * 3, T44: 8 * 3, T51: 12}
    assert df.complaints.notna().all()


def test_categories_add_up_to_totals(df):
    cats = df[~df.is_group_total]
    for (table, group, year), part in cats.groupby(["table", "entity_group", "year"]):
        assert part.complaints.sum() == total(df, table, year, group), (table, group, year)


def test_percentages_match_counts(df):
    cats = df[~df.is_group_total & df.share_of_group_pct.notna()]
    assert len(cats) == len(df[~df.is_group_total])  # every category has a %
    for _, row in cats.iterrows():
        recomputed = 100 * row.complaints / total(df, row.table, row.year, row.entity_group)
        assert abs(recomputed - row.share_of_group_pct) < 0.01, row.to_dict()


@pytest.mark.parametrize("scheme,year", [(s, y) for s in SCHEME_TABLE for y in STATED[s]])
def test_scheme_tables_match_table_1_1(df, scheme, year):
    assert total(df, SCHEME_TABLE[scheme], year) == STATED[scheme][year]


@pytest.mark.parametrize("year", STATED["Sub Total"])
def test_appendix_grand_total_matches_table_1_1(df, year):
    assert total(df, APP, year, "All groups") == STATED["Sub Total"][year]
    groups = df[(df.table == APP) & (df.year == year) & df.is_group_total
                & (df.entity_group != "All groups")]
    assert groups.complaints.sum() == STATED["Sub Total"][year]


def test_parts_add_up_to_full_year(df):
    # Old-scheme part + RB-IOS part = full year 2021-22.
    pre = sum(total(df, SCHEME_TABLE[s], PRE) for s in ("BOS", "OSNBFC", "ODT"))
    assert pre + total(df, T51, POST) == total(df, APP, "2021-22", "All groups")


def test_rb_ios_complaints_shared_out_among_groups(df):
    # Appendix 1.1 puts the 72,580 RB-IOS complaints into the three groups.
    pairs = [("Banks", T24), ("NBFCs", T33), ("NBPSPs", T44)]
    added = {g: total(df, APP, "2021-22", g) - total(df, t, PRE) for g, t in pairs}
    assert added == {"Banks": 58_889, "NBFCs": 12_875, "NBPSPs": 816}
    assert sum(added.values()) == STATED["RB-IOS"][POST]


def test_known_list_of_full_year_smaller_than_part_year(df):
    # A full year cannot have fewer complaints than part of it, unless
    # complaints were moved between categories. Pin down exactly where.
    full = df[(df.table == APP) & (df.year == "2021-22") & ~df.is_group_total]
    part = df[df.table.isin([T24, T33, T44]) & (df.year == PRE) & ~df.is_group_total]
    part_group = {"Banks": "Banks", "NBFCs": "NBFCs", "OSDT": "NBPSPs"}
    part_names = {"Other categories": "Others"}
    part_values = {(part_group[r.entity_group], part_names.get(r.category_as_printed, r.category_as_printed)):
                   r.complaints for _, r in part.iterrows()}
    smaller = {(r.entity_group, r.category_as_printed) for _, r in full.iterrows()
               if (r.entity_group, r.category_as_printed) in part_values
               and r.complaints < part_values[(r.entity_group, r.category_as_printed)]}
    assert smaller == FULL_YEAR_SMALLER_THAN_PART
