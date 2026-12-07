"""Build data/clean/category_complaints.csv: one tidy table of complaints
received at the Ombudsman offices, by year, entity group and common category,
2018-19 to 2025-26.

STEPS
1. For each year, take ONE source (the year's own report; see SOURCES).
   Where a year is printed in several reports, the tests have already shown
   that they agree, so the choice does not change the numbers.
2. Apply data/category_mapping.csv: printed category -> common category,
   and sum the printed rows that map to the same common category.
3. Add the period, the scheme era, and a vs_previous_year flag that says
   whether comparing with the previous year is fair, and why not if it is not.
4. Write one row per (year, entity group, common category). Group totals
   are NOT stored (they would be double-counted by a SQL SUM); the tests
   check that the categories add up to RBI's printed totals.

Run from the project folder (after the extract scripts and the mapping):
    .venv\\Scripts\\python src\\build_tidy_category.py
"""
from pathlib import Path

import pandas as pd

MAPPING = Path("data/category_mapping.csv")
OUT = Path("data/clean/category_complaints.csv")
EX = Path("data/extracted")

# year -> (file in data/extracted, year label in that file, table to use or None for all)
SOURCES = {
    "2018-19": ("2018-19_category.csv", "2018-19", None),
    "2019-20": ("2019-20_category.csv", "2019-20", None),
    "2020-21": ("2020-21_category.csv", "2020-21 (Apr-Mar)", None),
    "2021-22": ("2021-22_category.csv", "2021-22", "Appendix 1.1"),
    "2022-23": ("2022-23_category.csv", "2022-23", None),
    "2023-24": ("2023-24_appendix_1_6_category.csv", "2023-24", None),
    "2024-25": ("2024-25_appendix_1_6_category.csv", "2024-25", None),
    "2025-26": ("2025-26_category.csv", "2025-26", None),
}

# year -> (period start, period end, months, scheme era)
PERIODS = {
    "2018-19": ("2018-07-01", "2019-06-30", 12, "separate schemes (BOS, OSNBFC)"),
    "2019-20": ("2019-07-01", "2020-06-30", 12, "separate schemes (BOS, OSNBFC, OSDT)"),
    "2020-21": ("2020-04-01", "2021-03-31", 12, "separate schemes (BOS, OSNBFC, OSDT)"),
    "2021-22": ("2021-04-01", "2022-03-31", 12, "transition: old schemes to 11 Nov 2021, RB-IOS from 12 Nov 2021"),
    "2022-23": ("2022-04-01", "2023-03-31", 12, "RB-IOS 2021"),
    "2023-24": ("2023-04-01", "2024-03-31", 12, "RB-IOS 2021"),
    "2024-25": ("2024-04-01", "2025-03-31", 12, "RB-IOS 2021"),
    "2025-26": ("2025-04-01", "2026-03-31", 12, "RB-IOS 2021"),
}

YEARS = list(SOURCES)
COMPARABLE = "comparable"
NOT_COMPARABLE = {
    "2020-21": ("not comparable: 2020-21 is Apr 2020-Mar 2021 and 2019-20 is Jul 2019-Jun 2020, "
                "so Apr-Jun 2020 is in both"),
    "2021-22": ("not comparable: scheme change on 12 Nov 2021; RBI says 2021-22 is not strictly "
                "comparable, and RBI moved complaints between categories when combining schemes"),
    "2022-23": ("not comparable: first full RB-IOS year; RBI says the years are not strictly "
                "comparable (from 12 Nov 2021, complaints closed at CRPC are excluded)"),
}
CIC_PART_YEAR = ("not comparable: CICs came under RB-IOS on 1 Sep 2022, so 2022-23 covers "
                 "only about 7 months for CICs")


def vs_previous_year(year, group, first_year_of_group):
    if year == first_year_of_group:
        return "no previous year in this dataset"
    if group == "Credit Information Companies" and year == "2023-24":
        return CIC_PART_YEAR
    return NOT_COMPARABLE.get(year, COMPARABLE)


def load_source(year):
    file, label, table = SOURCES[year]
    df = pd.read_csv(EX / file)
    df = df[(df.year == label) & ~df.is_group_total]
    if table:
        df = df[df.source_table.str.startswith(table)]
    assert df.complaints.notna().all(), f"{year}: missing counts in chosen source"
    df = df.assign(year=year)  # "2020-21 (Apr-Mar)" -> "2020-21"
    return df


def main():
    mapping = pd.read_csv(MAPPING)
    raw = pd.concat(load_source(y) for y in YEARS)
    raw = raw.merge(mapping, on=["entity_group", "category_as_printed"], how="left",
                    validate="many_to_one")
    assert raw.common_category.notna().all(), "unmapped category: rebuild the mapping"

    # Sum printed rows into common categories, keeping where each came from.
    def pages(s):
        return ";".join(str(p) for p in sorted(set(s)))

    tidy = (raw.groupby(["year", "common_entity_group", "common_category"], sort=False)
            .agg(value=("complaints", "sum"),
                 source_report=("report", "first"),
                 source_table=("source_table", lambda s: "; ".join(sorted(set(s)))),
                 source_page=("source_page_pdf", pages),
                 source_page_printed=("source_page_printed", pages),
                 printed_categories=("category_as_printed", lambda s: " + ".join(s)))
            .reset_index()
            .rename(columns={"common_entity_group": "entity_group",
                             "common_category": "dimension_value"}))

    tidy["dimension"] = "complaint category"
    tidy["metric"] = "complaints received at ORBIOs"
    tidy["value"] = tidy["value"].astype(int)
    for i, col in enumerate(["period_start", "period_end", "months", "scheme_era"]):
        tidy[col] = tidy.year.map(lambda y: PERIODS[y][i])
    first_year = tidy.groupby("entity_group").year.min()
    tidy["vs_previous_year"] = [vs_previous_year(y, g, first_year[g])
                                for y, g in zip(tidy.year, tidy.entity_group)]

    cols = ["year", "period_start", "period_end", "months", "scheme_era", "entity_group",
            "dimension", "dimension_value", "metric", "value", "vs_previous_year",
            "source_report", "source_table", "source_page", "source_page_printed",
            "printed_categories"]
    tidy = tidy[cols].sort_values(["entity_group", "dimension_value", "year"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tidy.to_csv(OUT, index=False, encoding="utf-8")
    print(f"Wrote {len(tidy)} rows to {OUT}")


if __name__ == "__main__":
    main()
