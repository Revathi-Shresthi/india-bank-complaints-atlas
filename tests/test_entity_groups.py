"""Validation tests for the bank-group tables:
data/extracted/entity_groups.csv, data/extracted/conversion_ratio.csv
and their tidy versions in data/clean/.

Run first:  src/extract_entity_groups.py, src/extract_conversion_ratio.py,
            src/build_tidy_entity_groups.py
"""
from pathlib import Path

import pandas as pd
import pytest

from build_tidy_entity_groups import GROUPS

EX_COUNTS = Path("data/extracted/entity_groups.csv")
EX_RATIO = Path("data/extracted/conversion_ratio.csv")
TIDY_COUNTS = Path("data/clean/entity_group_complaints.csv")
TIDY_RATIO = Path("data/clean/conversion_ratio.csv")

# Stated totals typed by hand from OTHER tables:
#   BOS years: 2018-19 report Appendix I (PDF p51); 2019-20 report Table 2.5 (PDF p33)
#   all-scheme years: Table 1.1 of the 2021-22 (PDF p23), 2022-23 (PDF p16),
#   2024-25 (PDF p18) and 2025-26 (PDF p16) reports
STATED_BOS = {"2016-17": 130_987, "2017-18": 163_590, "2018-19": 195_901, "2019-20": 308_630}
STATED_ALL = {"2019-20": 330_543, "2020-21 (Apr-Mar)": 382_292, "2021-22": 304_496,
              "2022-23": 234_690, "2023-24": 293_924, "2024-25": 296_321, "2025-26": 367_855}
# 2021-22 parts, also from the 2021-22 report's Table 1.1: BOS + OSNBFC + OSDT, and RB-IOS
STATED_2021_22_PARTS = {"2021-22 (Apr 1-Nov 11)": 209_196 + 20_439 + 2_281,
                        "2021-22 (Nov 12-Mar 31)": 72_580}
BOS_REPORTS = {"2018-19", "2019-20"}
BANK_SERIES = ["Public sector banks", "Private sector banks", "Foreign banks",
               "Payments and small finance banks", "RRBs and urban co-op banks"]


@pytest.fixture(scope="module")
def ex():
    assert EX_COUNTS.exists(), "run src/extract_entity_groups.py first"
    d = pd.read_csv(EX_COUNTS)
    d = d[d.complaints.notna()].copy()
    d["series_group"] = d.entity_group_as_printed.map(lambda n: "Total" if n == "Total" else GROUPS[n][1])
    return d


@pytest.fixture(scope="module")
def ratio():
    assert EX_RATIO.exists(), "run src/extract_conversion_ratio.py first"
    d = pd.read_csv(EX_RATIO)
    d["entity_group"] = d.bank_group_as_printed.map(lambda n: GROUPS[n][0])
    return d


# ------------------------------- counts ---------------------------------
def test_every_printed_name_is_mapped():
    names = set(pd.read_csv(EX_COUNTS).entity_group_as_printed) - {"Total"}
    assert names <= set(GROUPS), names - set(GROUPS)


def test_groups_add_up_to_printed_total(ex):
    for (report, year), part in ex.groupby(["report", "year"]):
        groups = part[~part.is_total].complaints.sum()
        assert groups == part[part.is_total].complaints.item(), (report, year)


def test_totals_match_stated(ex):
    totals = ex[ex.is_total]
    checked = 0
    for _, r in totals.iterrows():
        stated = (STATED_BOS if r.report in BOS_REPORTS else
                  {**STATED_ALL, **STATED_2021_22_PARTS}).get(r.year)
        if stated is not None:
            assert r.complaints == stated, (r.report, r.year)
            checked += 1
    assert checked == len(totals)  # every printed total was checked


def test_reports_agree_where_they_overlap(ex):
    # Compare by series_group (so a split group is compared with its combined
    # version). BOS-only tables are compared on bank groups only, because their
    # 'Others' covers only the Banking Ombudsman Scheme.
    rows = ex[~ex.is_total].copy()
    rows["scope"] = rows.report.map(lambda r: "BOS" if r in BOS_REPORTS else "all")
    sums = rows.groupby(["year", "series_group", "report", "scope"]).complaints.sum().reset_index()
    compared = 0
    for (year, group), part in sums.groupby(["year", "series_group"]):
        if group not in BANK_SERIES:
            part = part[part.scope == "all"]
        if part.report.nunique() > 1:
            assert part.complaints.nunique() == 1, (year, group, part.to_dict("records"))
            compared += 1
    assert compared == 58  # (year, group) pairs printed in 2+ reports; pinned so changes are noticed


def test_tidy_counts(ex):
    t = pd.read_csv(TIDY_COUNTS)
    assert not t.duplicated(["year", "entity_group"]).any()
    assert sorted(t.year.unique()) == ["2018-19", "2019-20", "2020-21", "2021-22",
                                       "2022-23", "2023-24", "2024-25", "2025-26"]
    sums = t.groupby("year").value.sum()
    assert sums["2018-19"] == STATED_BOS["2018-19"]          # BOS-only year
    for year in ["2019-20", "2021-22", "2022-23", "2023-24", "2024-25", "2025-26"]:
        assert sums[year] == STATED_ALL[year], year
    assert sums["2020-21"] == STATED_ALL["2020-21 (Apr-Mar)"]
    assert (t.source_report >= t.year).all()                  # never from an earlier report


# ------------------------------- ratios ---------------------------------
def test_ratio_charts_fully_read(ratio):
    assert ratio.groupby("report").size().to_dict() == {
        "2021-22": 10, "2022-23": 15, "2023-24": 15, "2024-25": 15}
    assert ratio.conversion_ratio_pct.between(0, 100).all()


def test_ratio_label_heights_match_values(ratio):
    # A bigger value has a taller bar, so its label sits higher on the page
    # (smaller 'bottom'). If a label was read backwards or matched to the wrong
    # bar, the order breaks.
    for report, part in ratio.groupby("report"):
        part = part.sort_values("conversion_ratio_pct")
        bottoms = part.label_bottom.tolist()
        assert all(b1 >= b2 - 1 for b1, b2 in zip(bottoms, bottoms[1:])), report


def test_ratio_same_in_every_report(ratio):
    for (year, group), part in ratio.groupby(["year", "entity_group"]):
        assert part.conversion_ratio_pct.nunique() == 1, (year, group, part.to_dict("records"))
    assert ratio.groupby(["year", "entity_group"]).report.nunique().max() == 3


@pytest.mark.parametrize("report,year,prev", [
    # Each report's text: "all bank groups have improved/declined ... except Small Finance Banks"
    ("2021-22", "2021-22", "2020-21"),   # 2021-22 report para 1.31 (PDF p37)
    ("2022-23", "2022-23", "2021-22"),   # 2022-23 report para 1.24 (PDF p28)
    ("2024-25", "2024-25", "2023-24"),   # 2024-25 report para 1.26 (PDF p25)
])
def test_ratio_matches_report_text(ratio, report, year, prev):
    part = ratio[ratio.report == report].pivot(index="entity_group", columns="year",
                                               values="conversion_ratio_pct")
    went_up = set(part.index[part[year] > part[prev]])
    assert went_up == {"Small finance banks"}
