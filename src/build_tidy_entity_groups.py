"""Build two tidy tables from the extracted bank-group data:

  data/clean/entity_group_complaints.csv   complaints received, by year and entity group
  data/clean/conversion_ratio.csv          complaint conversion ratio (%), by year and bank group

SOURCE RULE: for each year, use the LATEST report that prints it. Later
reports split some groups more finely (e.g. Payments banks vs Small finance
banks from 2021-22 on). The tests show that every report gives the same
numbers wherever they overlap, so this choice changes the detail, not the values.

GROUP NAMES: each printed name maps to
  entity_group  the finest common name   (e.g. "Small finance banks")
  series_group  a group that exists in EVERY year, for trends
                (e.g. "Payments and small finance banks", because early
                reports combine payments banks and small finance banks)
  sector        Banks / NBFCs / Payment system participants / CICs / Others

Run from the project folder:
    .venv\\Scripts\\python src\\build_tidy_entity_groups.py
"""
from pathlib import Path

import pandas as pd

from build_tidy_category import NOT_COMPARABLE, PERIODS

EX = Path("data/extracted")
CLEAN = Path("data/clean")

PSB, PVT, FOR = "Public sector banks", "Private sector banks", "Foreign banks"
PAY_SFB, RRB_UCB = "Payments and small finance banks", "RRBs and urban co-op banks"
NBFC, PSP, CIC, OTH = "NBFCs", "Payment system participants", "Credit Information Companies", "Others"

# printed name -> (entity_group, series_group, sector)
GROUPS = {
    "Nationalized Banks": ("Nationalised banks", PSB, "Banks"),
    "SBI": ("SBI", PSB, "Banks"),
    "Public Sector Banks": (PSB, PSB, "Banks"),
    "Private Sector Banks": (PVT, PVT, "Banks"),
    "Payments and Small Finance Banks": (PAY_SFB, PAY_SFB, "Banks"),
    "Payments Banks": ("Payments banks", PAY_SFB, "Banks"),
    "Scheduled Payments Banks": ("Payments banks", PAY_SFB, "Banks"),
    "Small Finance Banks": ("Small finance banks", PAY_SFB, "Banks"),
    "Foreign Banks": (FOR, FOR, "Banks"),
    "RRBs/ Scheduled Primary Urban Co-op. Banks": (RRB_UCB, RRB_UCB, "Banks"),
    "RRBs/ Urban Co-op. Banks": (RRB_UCB, RRB_UCB, "Banks"),
    "Regional Rural Banks": ("Regional rural banks", RRB_UCB, "Banks"),
    "Urban Co-op. Banks": ("Urban co-op banks", RRB_UCB, "Banks"),
    "Co-operative Banks": ("Urban co-op banks", RRB_UCB, "Banks"),  # 2025-26 name; same figures as 'Urban Co-op. Banks'
    "NBFC": (NBFC, NBFC, NBFC),
    "Non-Banking Financial Companies": (NBFC, NBFC, NBFC),
    "PPI/BBPOU": (PSP, PSP, PSP),
    "P PI/BBPOU": (PSP, PSP, PSP),
    "NB-PSP": (PSP, PSP, PSP),
    "NBPSP": (PSP, PSP, PSP),
    "Non-Bank Payment System Participants": (PSP, PSP, PSP),
    "Credit Information Companies": (CIC, CIC, CIC),
    "Others": (OTH, OTH, OTH),
}

# year -> report to take it from (the latest report that prints it)
COUNT_SOURCE = {"2018-19": "2019-20", "2019-20": "2021-22", "2020-21": "2022-23",
                "2021-22": "2023-24", "2022-23": "2024-25", "2023-24": "2025-26",
                "2024-25": "2025-26", "2025-26": "2025-26"}
COUNT_YEAR_LABEL = {"2020-21": "2020-21 (Apr-Mar)"}  # how the year is labelled in that report
RATIO_SOURCE = {"2020-21": "2022-23", "2021-22": "2023-24", "2022-23": "2024-25",
                "2023-24": "2024-25", "2024-25": "2024-25"}

OTHERS_SCOPE = ("not comparable: 2018-19 'Others' is from the Banking Ombudsman Scheme only "
                "(entities not covered by BOS); from 2019-20 it covers all schemes")
SBI_CARDS = ("not comparable: scheme change on 12 Nov 2021 (see category table); also, 2021-22 "
             "public sector bank figures include SBI Cards, which was under BOS until RB-IOS")
CIC_PART = ("not comparable: CICs came under RB-IOS on 1 Sep 2022, so 2022-23 covers only "
            "about 7 months for CICs")


def vs_previous(year, group, first_year):
    if year == first_year:
        return "no previous year in this dataset"
    if group == OTH and year == "2019-20":
        return OTHERS_SCOPE
    if group in (PSB, "Nationalised banks", "SBI") and year == "2021-22":
        return SBI_CARDS
    if group == CIC and year == "2023-24":
        return CIC_PART
    return NOT_COMPARABLE.get(year, "comparable")


def add_common_columns(df, dimension, metric):
    df["entity_group"], df["series_group"], df["sector"] = zip(*df.printed_as.map(GROUPS))
    df["dimension"] = dimension
    df["dimension_value"] = df.entity_group
    df["metric"] = metric
    for i, col in enumerate(["period_start", "period_end", "months", "scheme_era"]):
        df[col] = df.year.map(lambda y: PERIODS[y][i])
    first = df.groupby("entity_group").year.min()
    df["vs_previous_year"] = [vs_previous(y, g, first[g]) for y, g in zip(df.year, df.entity_group)]
    return df[["year", "period_start", "period_end", "months", "scheme_era", "entity_group",
               "series_group", "sector", "dimension", "dimension_value", "metric", "value",
               "vs_previous_year", "source_report", "source_table", "source_page",
               "source_page_printed", "printed_as"]].sort_values(["entity_group", "year"])


def build_counts():
    ex = pd.read_csv(EX / "entity_groups.csv")
    parts = []
    for year, report in COUNT_SOURCE.items():
        label = COUNT_YEAR_LABEL.get(year, year)
        part = ex[(ex.report == report) & (ex.year == label) & ~ex.is_total & ex.complaints.notna()]
        assert len(part), f"no rows for {year} in the {report} report"
        parts.append(part.assign(year=year))
    df = pd.concat(parts).rename(columns={
        "complaints": "value", "report": "source_report",
        "entity_group_as_printed": "printed_as", "source_page_pdf": "source_page"})
    df["value"] = df.value.astype(int)
    return add_common_columns(df, "entity group", "complaints received at ORBIOs")


def build_ratios():
    ex = pd.read_csv(EX / "conversion_ratio.csv")
    parts = [ex[(ex.report == report) & (ex.year == year)] for year, report in RATIO_SOURCE.items()]
    df = pd.concat(parts).rename(columns={
        "conversion_ratio_pct": "value", "report": "source_report",
        "bank_group_as_printed": "printed_as", "source_page_pdf": "source_page"})
    return add_common_columns(df, "entity group", "complaint conversion ratio (%)")


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    counts, ratios = build_counts(), build_ratios()
    counts.to_csv(CLEAN / "entity_group_complaints.csv", index=False, encoding="utf-8")
    ratios.to_csv(CLEAN / "conversion_ratio.csv", index=False, encoding="utf-8")
    print(f"Wrote {len(counts)} rows to {CLEAN / 'entity_group_complaints.csv'}")
    print(f"Wrote {len(ratios)} rows to {CLEAN / 'conversion_ratio.csv'}")


if __name__ == "__main__":
    main()
