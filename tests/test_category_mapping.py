"""Tests for data/category_mapping.csv.

Build it first:   .venv\\Scripts\\python src\\build_category_mapping.py

The key test: many years are printed in two or three reports, sometimes in
OLD category names and sometimes in NEW ones (after RBI re-sorted them).
If the mapping is right, every report gives the SAME number for each
(year, common group, common category).
"""
import glob
from pathlib import Path

import pandas as pd
import pytest

MAPPING = Path("data/category_mapping.csv")
BASES = {"same category", "RBI merge", "rollup", "not for trends"}


@pytest.fixture(scope="module")
def mapping():
    assert MAPPING.exists(), "run src/build_category_mapping.py first"
    return pd.read_csv(MAPPING)


@pytest.fixture(scope="module")
def mapped(mapping):
    extracted = pd.concat(pd.read_csv(f) for f in sorted(glob.glob("data/extracted/*_category.csv")))
    cats = extracted[~extracted.is_group_total & extracted.complaints.notna()]
    out = cats.merge(mapping, on=["entity_group", "category_as_printed"], how="left",
                     validate="many_to_one")
    return out


def test_every_extracted_category_is_mapped_once(mapping, mapped):
    assert not mapping.duplicated(["entity_group", "category_as_printed"]).any()
    assert mapped.common_category.notna().all()


def test_every_mapping_row_is_explained(mapping):
    assert set(mapping.basis) <= BASES
    assert mapping.notes.notna().all() and (mapping.notes.str.len() > 10).all()


def test_rbi_merges_are_backed_by_evidence(mapping):
    merges = mapping[mapping.basis == "RBI merge"]
    assert merges.notes.str.startswith("RBI merge:").all()


def test_same_year_same_answer_in_every_report(mapped):
    # Sum each (report, table, year) into common categories. Then for each
    # (year, common group, common category), all reports must agree.
    usable = mapped[mapped.basis != "not for trends"]
    sums = (usable.groupby(["year", "common_entity_group", "common_category",
                            "report", "source_table"]).complaints.sum().reset_index())
    disagree = (sums.groupby(["year", "common_entity_group", "common_category"])
                .complaints.agg(["min", "max", "count"]))
    multi = disagree[disagree["count"] > 1]
    assert len(multi) > 50, "expected many years to be printed in more than one report"
    bad = multi[multi["min"] != multi["max"]]
    assert bad.empty, f"reports disagree after mapping:\n{bad}"
