"""Validation tests for the category tables of the RBI Ombudsman
Annual Report 2018-19: Table 1 (BOS, banks) and Table 11 (NBFC-Os).

Run the extraction first, then:   .venv\\Scripts\\python -m pytest

STATED numbers were typed by hand from the report, from tables OTHER than the
ones extracted, so they are an independent check.
"""
from pathlib import Path

import pandas as pd
import pytest

CSV = Path("data/extracted/2018-19_category.csv")

# Complaints received by the Banking Ombudsman offices (OBOs).
# Source: Appendix I "Number of complaints received by OBOs",
# printed p41 / PDF p51. (Also in the summary, PDF p8.)
STATED_BOS_TOTAL = {"2016-17": 130_987, "2017-18": 163_590, "2018-19": 195_901}

# Complaints received by the NBFC Ombudsman offices.
# Source: Table 12 "Disposal of complaints by NBFC-Os", printed p21 / PDF p31,
# and the summary, PDF p9 ("675 in four months ... to 3,991 in 2018-19").
STATED_NBFC_TOTAL = {"2017-18": 675, "2018-19": 3_991}

# Grounds added to BOS in July 2017 (PDF p21): blank in 2016-17.
NEW_GROUNDS_2017 = {"Mobile / Electronic Banking", "Para-Banking"}


@pytest.fixture(scope="module")
def df():
    assert CSV.exists(), f"{CSV} not found: run src/extract_2018_19_category.py first"
    return pd.read_csv(CSV)


@pytest.fixture(scope="module")
def bos(df):
    return df[df.entity_group == "Banks"]


@pytest.fixture(scope="module")
def nbfc(df):
    return df[df.entity_group == "NBFCs"]


def test_row_counts(bos, nbfc):
    # BOS: 16 grounds + Total, 3 years. NBFC: 12 grounds + Total, 2 years.
    assert len(bos) == 17 * 3
    assert len(nbfc) == 13 * 2


def test_only_new_grounds_are_blank_in_2016_17(bos):
    blank = bos[bos.complaints.isna()]
    assert set(blank.year) == {"2016-17"}
    assert set(blank.category_as_printed) == NEW_GROUNDS_2017
    assert blank.note.str.contains("not applicable").all()


@pytest.mark.parametrize("year", STATED_BOS_TOTAL)
def test_bos_categories_add_up_to_total(bos, year):
    part = bos[bos.year == year]
    assert part[~part.is_group_total].complaints.sum() == part[part.is_group_total].complaints.item()


@pytest.mark.parametrize("year", STATED_BOS_TOTAL)
def test_bos_total_matches_appendix_I(bos, year):
    total = bos[(bos.year == year) & bos.is_group_total].complaints.item()
    assert total == STATED_BOS_TOTAL[year]


def test_bos_percentages_match_counts(bos):
    cats = bos[~bos.is_group_total & bos.complaints.notna()]
    assert cats.share_of_group_pct.notna().all()
    for _, row in cats.iterrows():
        recomputed = 100 * row.complaints / STATED_BOS_TOTAL[row.year]
        assert abs(recomputed - row.share_of_group_pct) < 0.01, row.to_dict()


@pytest.mark.parametrize("year", STATED_NBFC_TOTAL)
def test_nbfc_categories_add_up_to_total(nbfc, year):
    part = nbfc[nbfc.year == year]
    assert part[~part.is_group_total].complaints.sum() == part[part.is_group_total].complaints.item()


@pytest.mark.parametrize("year", STATED_NBFC_TOTAL)
def test_nbfc_total_matches_table_12(nbfc, year):
    total = nbfc[(nbfc.year == year) & nbfc.is_group_total].complaints.item()
    assert total == STATED_NBFC_TOTAL[year]


def test_nbfc_2017_18_flagged_as_part_year(nbfc):
    assert nbfc[nbfc.year == "2017-18"].note.str.contains("4 months").all()
    assert not nbfc[nbfc.year == "2018-19"].note.str.contains("4 months").any()
