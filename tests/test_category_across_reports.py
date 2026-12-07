"""Cross-checks between reports for Appendix 1.6 (category-wise complaints).

Each report repeats the two previous years. Where two reports cover the same
year, the numbers should agree. A failure means either RBI revised a number
(worth noting in the README) or one extraction is wrong (must fix).

The name matching below is a small preview of category_mapping.csv.
"""
from pathlib import Path

import pandas as pd
import pytest

R2324 = Path("data/extracted/2023-24_appendix_1_6_category.csv")
R2425 = Path("data/extracted/2024-25_appendix_1_6_category.csv")
OVERLAP_YEARS = ["2022-23", "2023-24"]

# Entity group names: 2023-24 report -> 2024-25 report
GROUP_NAMES = {"Banks": "Banks", "NBFCs": "NBFCs", "PSOs/PSPs": "NBPSPs", "CICs": "CICs"}

# Bank category names: 2023-24 report -> 2024-25 report
BANK_CATEGORIES = {
    "Mobile / electronic banking": "Mobile / Electronic banking",
    "Loans and Advances": "Loans and advances",
    "Opening/Operation of Deposit accounts": "Deposit Accounts related",
    "Credit Cards": "Credit Cards",
    "ATM /CDM/ Debit Cards": "ATM / Debit Cards",
    "Pension related": "Pension payments",
    "Remittances and Collection of instruments": "Remittances",
    "Para-banking": "Para banking",
    "Notes and Coins": "Notes and Coins",
    "Other products and services": "Other products and services",
}


@pytest.fixture(scope="module")
def both():
    for p in (R2324, R2425):
        assert p.exists(), f"{p} not found: run its extraction script first"
    a, b = pd.read_csv(R2324), pd.read_csv(R2425)
    return a[a.year.isin(OVERLAP_YEARS)], b[b.year.isin(OVERLAP_YEARS)]


def value(df, year, group, category):
    return df[(df.year == year) & (df.entity_group == group)
              & (df.category_as_printed == category)].complaints.item()


@pytest.mark.parametrize("year", OVERLAP_YEARS)
@pytest.mark.parametrize("group_2324", GROUP_NAMES)
def test_group_totals_agree(both, year, group_2324):
    a, b = both
    group_2425 = GROUP_NAMES[group_2324]
    total_a = a[(a.year == year) & (a.entity_group == group_2324) & a.is_group_total].complaints.item()
    total_b = b[(b.year == year) & (b.entity_group == group_2425) & b.is_group_total].complaints.item()
    assert total_a == total_b


@pytest.mark.parametrize("year", OVERLAP_YEARS)
@pytest.mark.parametrize("cat_2324", BANK_CATEGORIES)
def test_bank_categories_agree(both, year, cat_2324):
    a, b = both
    assert value(a, year, "Banks", cat_2324) == value(b, year, "Banks", BANK_CATEGORIES[cat_2324])


@pytest.mark.parametrize("year", OVERLAP_YEARS)
def test_nbfc_split_agrees(both, year):
    # The 2023-24 report has 2 NBFC categories; the 2024-25 report splits
    # "Other products and services" into "Credit Cards" + "Others".
    a, b = both
    assert value(a, year, "NBFCs", "Loans and Advances") == value(b, year, "NBFCs", "Loans & Advances")
    assert value(a, year, "NBFCs", "Other products and services") == (
        value(b, year, "NBFCs", "Credit Cards") + value(b, year, "NBFCs", "Others"))


# ---------------------------------------------------------------------------
# 2018-19 report vs 2019-20 report: overlap years 2017-18 and 2018-19.
# ---------------------------------------------------------------------------
R1819 = Path("data/extracted/2018-19_category.csv")
R1920 = Path("data/extracted/2019-20_category.csv")
OLD_OVERLAP = ["2017-18", "2018-19"]

# Category names: 2019-20 report -> 2018-19 report
BOS_NAMES_1920_TO_1819 = {
    "ATM / Debit Cards": "ATM/ Debit Cards",
    "Mobile / electronic banking": "Mobile / Electronic Banking",
    "Non-observance of FPC": "Non-observance of Fair Practice Code",
    "Credit Cards": "Credit Cards",
    "Failure to meet commitments": "Failure to Meet Commitments",
    "Levy of charges without prior notice": "Levy of Charges without Prior Notice",
    "Loans and advances": "Loans and Advances",
    "Non-adherence to BCSBI Codes": "Non-adherence to BCSBI Codes",
    "Deposit Accounts related": "Deposit Accounts",
    "Pension payments": "Pension Payments",
    "Remittances": "Remittances",
    "DSAs and recovery agents": "DSAs and Recovery Agents",
    "Para banking": "Para-Banking",
    "Notes and Coins": "Notes and Coins",
    "Others": "Others",
    "Out of purview of BOS": "Out of Purview of BO Scheme",
    "Total": "Total",
}
NBFC_NAMES_1920_TO_1819 = {
    "Non-adherence to FPC": "Non-Adherence to Fair Practices Code",
    "Non-observance of RBI directions": "Non-Observance RBI directions to NBFC",
    "Non transparency in contract/ loan": "No Transparency in Contract/Loan",
    "Levy of charges without prior notice": "Levying of Charges without Notice",
    "No communication about loan sanctioned": "No Communication about Loan Sanctioned",
    "Delay in repayment of deposits": "Delay in Repayment of Deposits",
    "Delay in release of securities/ documents": "Delay in release of securities/documents",
    "Delay in payment of interest": "Delay in Payment of Interest",
    "Non-understandable or no adequate notice on terms and conditions":
        "Non-understandable or No Adequate Notice on terms and conditions",
    "Non-understandable or non-issuance of sanction letter/ terms":
        "Non-understandable or Sanction Letter/Terms",
    "Not covered under Clause 8 of the Scheme": "Not Covered under the Clause 8 of the Scheme",
    "Other categories": "Other Categories",
    "Total": "Total",
}
OLD_CASES = ([("Banks", n, y) for n in BOS_NAMES_1920_TO_1819 for y in OLD_OVERLAP]
             + [("NBFCs", n, y) for n in NBFC_NAMES_1920_TO_1819 for y in OLD_OVERLAP])


@pytest.fixture(scope="module")
def old_pair():
    for p in (R1819, R1920):
        assert p.exists(), f"{p} not found: run its extraction script first"
    return pd.read_csv(R1819), pd.read_csv(R1920)


@pytest.mark.parametrize("group,name_1920,year", OLD_CASES)
def test_2018_19_and_2019_20_reports_agree(old_pair, group, name_1920, year):
    r1819, r1920 = old_pair
    names = BOS_NAMES_1920_TO_1819 if group == "Banks" else NBFC_NAMES_1920_TO_1819
    assert value(r1920, year, group, name_1920) == value(r1819, year, group, names[name_1920])


# ---------------------------------------------------------------------------
# 2019-20 report vs 2020-21 report: overlap year 2019-20, all three schemes.
# Most names differ only in capitals, spaces or punctuation, so we compare
# a simplified key (letters and digits only, lower case). Real renames are
# listed by hand.
# ---------------------------------------------------------------------------
R2021 = Path("data/extracted/2020-21_category.csv")

RENAMED_2021_TO_1920 = {
    ("NBFCs", "Others"): "Other categories",
    ("OSDT", "Mobile/Electronic Fund Transfers / Mobile/Electronic Banking"):
        "Mobile/ Electronic fund transfers",
    ("OSDT", "Prepaid Payment Instruments (PPI)"): "Non-adherence of RBI guidelines to PPI",
}


def simple(name):
    return "".join(ch for ch in name.lower() if ch.isalnum())


@pytest.fixture(scope="module")
def pair_1920():
    for p in (R1920, R2021):
        assert p.exists(), f"{p} not found: run its extraction script first"
    a = pd.read_csv(R1920)
    b = pd.read_csv(R2021)
    return a[a.year == "2019-20"], b[b.year == "2019-20"]


def test_2019_20_figures_agree_between_reports(pair_1920):
    old, new = pair_1920
    assert len(old) == len(new) == 38
    for _, row in new.iterrows():
        name = RENAMED_2021_TO_1920.get((row.entity_group, row.category_as_printed),
                                        row.category_as_printed)
        match = old[(old.entity_group == row.entity_group)
                    & (old.category_as_printed.map(simple) == simple(name))]
        assert len(match) == 1, f"no single match for {row.entity_group}: {name}"
        assert match.complaints.item() == row.complaints, (row.entity_group, name)


# ---------------------------------------------------------------------------
# 2021-22 report vs 2020-21 report: years 2019-20 and 2020-21 (Apr-Mar).
# All four 3-column tables in the 2021-22 report repeat those two years.
# ---------------------------------------------------------------------------
R2122 = Path("data/extracted/2021-22_category.csv")
GROUP_2122_TO_2021 = {"Banks": "Banks", "NBFCs": "NBFCs", "NBPSPs": "OSDT", "OSDT": "OSDT"}
RENAMED_2122_TO_2021 = {
    "Loans & Advances related / Non-adherence to FPC": "Non-adherence to FPC",
    "Other categories": "Others",
    "Total (Banks)": "Total", "Total (NBFCs)": "Total", "Total (NBPSPs)": "Total",
}


@pytest.fixture(scope="module")
def pair_2021():
    for p in (R2021, R2122):
        assert p.exists(), f"{p} not found: run its extraction script first"
    return pd.read_csv(R2021), pd.read_csv(R2122)


def test_2021_22_report_repeats_earlier_years_unchanged(pair_2021):
    old, new = pair_2021
    new = new[new.year.isin(["2019-20", "2020-21 (Apr-Mar)"]) & (new.entity_group != "All groups")]
    assert len(new) == 2 * (38 + 17 + 13 + 8)
    for _, row in new.iterrows():
        group = GROUP_2122_TO_2021[row.entity_group]
        name = RENAMED_2122_TO_2021.get(row.category_as_printed, row.category_as_printed)
        match = old[(old.year == row.year) & (old.entity_group == group)
                    & (old.category_as_printed.map(simple) == simple(name))]
        assert len(match) == 1, (row.source_table, group, name)
        assert match.complaints.item() == row.complaints, (row.source_table, group, name, row.year)


# ---------------------------------------------------------------------------
# 2021-22 report (Appendix 1.1, old categories) vs 2023-24 report
# (Appendix 1.6, new categories): year 2021-22. The 2023-24 report merged
# old categories; these sums show exactly how.
# ---------------------------------------------------------------------------
CONDUCT_GROUNDS = [  # old bank categories that are not a product
    "Non-observance of FPC", "Failure to meet commitments",
    "Levy of charges without prior notice", "Non-adherence to BCSBI Codes",
    "DSAs and recovery agents", "Out of purview of BOS", "Others",
]
MERGES_2324_FROM_2122 = {
    # (group in 2023-24 report, category in 2023-24 report): (group in 2021-22, [categories])
    ("Banks", "Mobile / electronic banking"): ("Banks", ["Mobile / electronic banking"]),
    ("Banks", "Loans and Advances"): ("Banks", ["Loans and advances"]),
    ("Banks", "Opening/Operation of Deposit accounts"): ("Banks", ["Deposit Accounts related"]),
    ("Banks", "Credit Cards"): ("Banks", ["Credit Cards"]),
    ("Banks", "ATM /CDM/ Debit Cards"): ("Banks", ["ATM / Debit Cards"]),
    ("Banks", "Pension related"): ("Banks", ["Pension payments"]),
    ("Banks", "Remittances and Collection of instruments"): ("Banks", ["Remittances"]),
    ("Banks", "Para-banking"): ("Banks", ["Para banking"]),
    ("Banks", "Notes and Coins"): ("Banks", ["Notes and Coins"]),
    ("Banks", "Other products and services"): ("Banks", CONDUCT_GROUNDS),
    ("NBFCs", "Loans and Advances"): ("NBFCs", ["Loans & Advances related / Non-adherence to FPC"]),
    ("PSOs/PSPs", "Mobile / electronic banking"): (
        "NBPSPs", ["Mobile/Electronic Fund Transfers / Mobile/Electronic Banking",
                   "Fund Transfers/ UPI/ BBPS/ Bharat QR Code"]),
}


@pytest.fixture(scope="module")
def pair_2122_2324():
    for p in (R2122, R2324):
        assert p.exists(), f"{p} not found: run its extraction script first"
    a = pd.read_csv(R2122)
    b = pd.read_csv(R2324)
    a = a[(a.year == "2021-22") & a.source_table.str.startswith("Appendix 1.1")]
    return a, b[b.year == "2021-22"]


@pytest.mark.parametrize("key", MERGES_2324_FROM_2122)
def test_2023_24_report_merges_2021_22_categories(pair_2122_2324, key):
    old, new = pair_2122_2324
    group_2122, parts = MERGES_2324_FROM_2122[key]
    old_sum = old[(old.entity_group == group_2122) & old.category_as_printed.isin(parts)]
    assert len(old_sum) == len(parts), parts
    assert old_sum.complaints.sum() == value(new, "2021-22", *key)


# ---------------------------------------------------------------------------
# 2022-23 report vs the reports around it.
# ---------------------------------------------------------------------------
R2223 = Path("data/extracted/2022-23_category.csv")
R2526 = Path("data/extracted/2025-26_category.csv")


@pytest.fixture(scope="module")
def d2223():
    assert R2223.exists(), f"{R2223} not found: run its extraction script first"
    return pd.read_csv(R2223)


def test_2022_23_report_uses_same_merges_as_2023_24_report(d2223):
    # The 2022-23 report's 2021-22 column must equal the 2023-24 report's
    # 2021-22 column, category by category (same new names, different wording).
    other = pd.read_csv(R2324)
    pairs = {
        ("Banks", "Mobile / electronic banking"): ("Banks", "Mobile / electronic banking"),
        ("Banks", "Loans and advances"): ("Banks", "Loans and Advances"),
        ("Banks", "Deposit Accounts related"): ("Banks", "Opening/Operation of Deposit accounts"),
        ("Banks", "ATM / Debit Cards"): ("Banks", "ATM /CDM/ Debit Cards"),
        ("Banks", "Credit Cards"): ("Banks", "Credit Cards"),
        ("Banks", "Pension payments"): ("Banks", "Pension related"),
        ("Banks", "Remittances"): ("Banks", "Remittances and Collection of instruments"),
        ("Banks", "Para banking"): ("Banks", "Para-banking"),
        ("Banks", "Notes and Coins"): ("Banks", "Notes and Coins"),
        ("Banks", "Others"): ("Banks", "Other products and services"),
        ("NBFCs", "Loans & Advances related / Non-adherence to FPC"): ("NBFCs", "Loans and Advances"),
        ("NBFCs", "Others"): ("NBFCs", "Other products and services"),
        ("PSOs/PSPs", "Mobile/Electronic Fund Transfers / Mobile/Electronic Banking"):
            ("PSOs/PSPs", "Mobile / electronic banking"),
        ("PSOs/PSPs", "Others"): ("PSOs/PSPs", "Other products and services"),
    }
    for year in ["2021-22", "2022-23"]:
        for (g1, c1), (g2, c2) in pairs.items():
            assert value(d2223, year, g1, c1) == value(other, year, g2, c2), (year, c1)


def test_2022_23_report_2020_21_others_is_old_conduct_grounds(d2223):
    # 2020-21 bank "Others" (1,57,712) = the seven old conduct-based grounds
    # in the 2020-21 report. PSOs/PSPs "Mobile/Electronic..." (2,599) =
    # OSDT mobile transfers + UPI/BBPS/QR. NBFC "Loans & Advances related /
    # Non-adherence to FPC" = old "Non-adherence to FPC".
    old = pd.read_csv(R2021)
    old = old[old.year == "2020-21 (Apr-Mar)"]

    def old_sum(group, names):
        part = old[(old.entity_group == group)
                   & old.category_as_printed.map(simple).isin([simple(n) for n in names])]
        assert len(part) == len(names), names
        return part.complaints.sum()

    y = "2020-21 (Apr-Mar)"
    assert value(d2223, y, "Banks", "Others") == old_sum("Banks", CONDUCT_GROUNDS)
    assert value(d2223, y, "PSOs/PSPs", "Mobile/Electronic Fund Transfers / Mobile/Electronic Banking") == \
        old_sum("OSDT", ["Mobile/Electronic Fund Transfers / Mobile/Electronic Banking",
                         "Fund Transfers/ UPI/ BBPS/ Bharat QR Code"])
    assert value(d2223, y, "NBFCs", "Loans & Advances related / Non-adherence to FPC") == \
        old_sum("NBFCs", ["Non-adherence to FPC"])
    for product in ["Mobile / electronic banking", "Loans and advances", "Deposit Accounts related",
                    "ATM / Debit Cards", "Credit Cards", "Pension payments", "Remittances",
                    "Para banking", "Notes and Coins"]:
        assert value(d2223, y, "Banks", product) == old_sum("Banks", [product]), product


# ---------------------------------------------------------------------------
# 2025-26 report vs 2024-25 report: years 2023-24 and 2024-25.
# Same layout and almost the same names, so compare by simplified name.
# ---------------------------------------------------------------------------
def test_2025_26_report_repeats_earlier_years_unchanged():
    for p in (R2425, R2526):
        assert p.exists(), f"{p} not found: run its extraction script first"
    old, new = pd.read_csv(R2425), pd.read_csv(R2526)
    new = new[new.year.isin(["2023-24", "2024-25"])]
    assert len(new) == 44
    for _, row in new.iterrows():
        match = old[(old.year == row.year) & (old.entity_group == row.entity_group)
                    & (old.category_as_printed.map(simple) == simple(row.category_as_printed))]
        assert len(match) == 1, (row.entity_group, row.category_as_printed)
        assert match.complaints.item() == row.complaints, (row.year, row.category_as_printed)
