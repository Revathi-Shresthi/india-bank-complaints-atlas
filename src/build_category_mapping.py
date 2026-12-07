"""Build data/category_mapping.csv: maps every category name printed in the
reports to one common set of categories, so years can be compared.

WHY A MAPPING IS NEEDED
Before Nov 2021 there were three schemes (BOS for banks, OSNBFC for NBFCs,
OSDT for digital payment companies), each with its own list of "grounds".
Many bank grounds described what went WRONG (e.g. "Non-observance of Fair
Practice Code"), not which PRODUCT it was about. RB-IOS (from Nov 12, 2021)
uses product categories only (loans, deposits, cards, ...).

WHERE THE RULES COME FROM
RBI itself re-sorted old categories into the new ones twice, and our tests
check that applying these rules reproduces RBI's numbers exactly:
  * 2022-23 report, Table 1.5: the year 2020-21 in new categories.
  * 2023-24 report, Appendix 1.6: the year 2021-22 in new categories.
RBI never re-sorted the years before 2020-21. Applying the same rules to them
is OUR choice, made the same way for every year (see the notes column).

HOW IT WORKS
1. Read every category name from data/extracted/*.csv.
2. Match each name to a rule below. Names are compared in a simplified form
   (lower case, letters and digits only), so "ATM/ Debit Cards" and
   "ATM / debit cards" match the same rule.
3. Write one row per (entity group, printed name). Stop with an error if any
   name has no rule.

Run from the project folder:
    .venv\\Scripts\\python src\\build_category_mapping.py
"""
import csv
import glob
from pathlib import Path

import pandas as pd

OUT = Path("data/category_mapping.csv")

# ---------------------------------------------------------------------------
# Common entity groups. The payment-company group had three names over time.
# ---------------------------------------------------------------------------
COMMON_GROUP = {
    "Banks": "Banks",
    "NBFCs": "NBFCs",
    "OSDT": "Payment system participants",       # 2019-20 to 2021-22 (OSDT scheme)
    "NBPSPs": "Payment system participants",     # 2021-22 App 1.1, 2024-25, 2025-26
    "PSOs/PSPs": "Payment system participants",  # 2022-23, 2023-24 reports
    "CICs": "Credit Information Companies",
    "All entities (RB-IOS)": "All entities (RB-IOS part-year only)",
}

# Evidence notes, reused below.
RBI_BANK_MERGE = ("RBI merge: 2022-23 report Table 1.5 (year 2020-21) and 2023-24 report "
                  "Appendix 1.6 (year 2021-22) put this ground into 'Others' / 'Other products "
                  "and services'; the sums match exactly (tests/test_category_across_reports.py)")
RBI_NBFC_MERGE = ("RBI merge: 2022-23 report Table 1.5 (year 2020-21) keeps only 'Non-adherence "
                  "to FPC' as 'Loans & Advances related' and puts every other NBFC ground in "
                  "'Others', even loan-related ones like delay in releasing securities")
RBI_PSP_MERGE = ("RBI merge: 2022-23 report Table 1.5 (year 2020-21) and 2023-24 report "
                 "Appendix 1.6 (year 2021-22) add mobile/electronic fund transfers and "
                 "UPI/BBPS/Bharat QR into one 'Mobile/electronic' category; sums match exactly")
BEFORE_2020 = ("RBI did not re-sort years before 2020-21; for 2016-17 to 2019-20 the same rule "
               "is applied by us")
PRODUCT_BREAK = ("Same product in old and new schemes. Caution across 2021-22: before RB-IOS, "
                 "complaints about this product made under a conduct ground (e.g. Fair Practice "
                 "Code, charges without notice) were counted in 'Other'; under RB-IOS they are "
                 "likely counted here, so the old counts are not like-for-like")

# ---------------------------------------------------------------------------
# Rules: (entity group, [printed names]) -> (common category, basis, note)
# basis: "same category"  only the wording differs between reports
#        "RBI merge"      RBI itself puts this into the common category
#        "rollup"         we combine a newer, finer split to keep one series
#        "not for trends" a part-year table with no entity-group split
# ---------------------------------------------------------------------------
RULES = [
    # ---- Banks: product categories (same in both systems) ----
    ("Banks", ["ATM / Debit Cards", "ATM /CDM/ Debit Cards"], "ATM / debit cards", "same category", PRODUCT_BREAK),
    ("Banks", ["Credit Cards"], "Credit cards", "same category", PRODUCT_BREAK),
    ("Banks", ["Deposit Accounts", "Deposit Accounts related", "Opening/Operation of Deposit accounts"],
     "Deposit accounts", "same category", PRODUCT_BREAK),
    ("Banks", ["Loans and Advances"], "Loans and advances", "same category", PRODUCT_BREAK),
    ("Banks", ["Mobile / Electronic Banking"], "Mobile / electronic banking", "same category",
     PRODUCT_BREAK + ". Became a BOS ground only in July 2017 (blank for 2016-17)"),
    ("Banks", ["Para-Banking"], "Para banking (mis-selling)", "same category",
     PRODUCT_BREAK + ". Mis-selling of third-party products; a BOS ground only from July 2017"),
    ("Banks", ["Pension Payments", "Pension related"], "Pension", "same category", PRODUCT_BREAK),
    ("Banks", ["Remittances", "Remittances and Collection of instruments"], "Remittances",
     "same category", PRODUCT_BREAK),
    ("Banks", ["Notes and Coins"], "Notes and coins", "same category", PRODUCT_BREAK),
    # ---- Banks: conduct-based grounds and residuals -> Other ----
    ("Banks", ["Non-observance of Fair Practice Code", "Non-observance of FPC"],
     "Other products and services", "RBI merge", RBI_BANK_MERGE + "; " + BEFORE_2020),
    ("Banks", ["Failure to Meet Commitments"], "Other products and services", "RBI merge",
     RBI_BANK_MERGE + "; " + BEFORE_2020),
    ("Banks", ["Levy of Charges without Prior Notice"], "Other products and services", "RBI merge",
     RBI_BANK_MERGE + "; " + BEFORE_2020),
    ("Banks", ["Non-adherence to BCSBI Codes"], "Other products and services", "RBI merge",
     RBI_BANK_MERGE + "; " + BEFORE_2020),
    ("Banks", ["DSAs and Recovery Agents"], "Other products and services", "RBI merge",
     RBI_BANK_MERGE + "; " + BEFORE_2020),
    ("Banks", ["Out of Purview of BO Scheme", "Out of purview of BOS"], "Other products and services",
     "RBI merge", RBI_BANK_MERGE + "; " + BEFORE_2020),
    ("Banks", ["Others", "Other products and services"], "Other products and services", "same category",
     "Before 2022-23 reports 'Others' is the old residual ground; from the 2022-23 report it is the "
     "merged category that also holds the conduct grounds above"),

    # ---- NBFCs ----
    ("NBFCs", ["Non-Adherence to Fair Practices Code", "Non-adherence to FPC",
               "Loans & Advances related / Non-adherence to FPC", "Loans and Advances", "Loans & Advances"],
     "Loans and advances", "RBI merge", RBI_NBFC_MERGE + "; " + BEFORE_2020),
    ("NBFCs", ["Non-Observance RBI directions to NBFC", "Non-observance of RBI directions",
               "No Transparency in Contract/Loan", "Non transparency in contract/ loan",
               "Levying of Charges without Notice", "Levy of charges without prior notice",
               "Delay in Repayment of Deposits", "Delay in release of securities/documents",
               "No Communication about Loan Sanctioned", "Delay in Payment of Interest",
               "Non-understandable or No Adequate Notice on terms and conditions",
               "Non-understandable or Sanction Letter/Terms",
               "Non-understandable or non-issuance of sanction letter/ terms",
               "Not Covered under the Clause 8 of the Scheme", "Not covered under Clause 8 of the Scheme",
               "Other Categories",
               "Others", "Other products and services"],
     "Other products and services", "RBI merge", RBI_NBFC_MERGE + "; " + BEFORE_2020),
    ("NBFCs", ["Credit Cards"], "Other products and services", "rollup",
     "NBFC credit cards are shown separately only from the 2024-25 report; earlier reports "
     "include them in 'Others' (2023-24 'Other products and services' = 2024-25 report's "
     "Credit Cards + Others, tested). Rolled up to keep one series; the split stays in data/extracted"),

    # ---- Payment system participants (OSDT / NBPSPs / PSOs/PSPs) ----
    ("PSP", ["Mobile/ Electronic fund transfers", "Mobile/Electronic Fund Transfers / Mobile/Electronic Banking",
             "Fund Transfers/ UPI/ BBPS/ Bharat QR Code", "Mobile / electronic banking",
             "Mobile/Electronic Banking"],
     "Mobile / electronic banking", "RBI merge", RBI_PSP_MERGE + "; " + BEFORE_2020),
    ("PSP", ["Non-adherence of RBI guidelines to PPI", "Prepaid Payment Instruments (PPI)",
             "Non-reversal of funds due to wrong beneficiary transfer by System Participant.",
             "Violation of RBI Directives in relation to fees / charges", "Out of subject",
             "Others", "Other products and services"],
     "Other products and services", "RBI merge", RBI_PSP_MERGE + "; " + BEFORE_2020),

    # ---- Credit Information Companies (only from Sep 2022) ----
    ("CICs", ["Loans and advances"], "Loans and advances", "same category", "CICs under RB-IOS from 1 Sep 2022"),
    ("CICs", ["Credit Cards"], "Credit cards", "same category", "CICs under RB-IOS from 1 Sep 2022"),
    ("CICs", ["Others", "Other products and services"], "Other products and services", "same category",
     "CICs under RB-IOS from 1 Sep 2022"),

    # ---- 2021-22 Table 5.1: RB-IOS Nov 12 2021 - Mar 31 2022, all entities together ----
    ("All entities (RB-IOS)", ["Loans and advances including Non-observance of FPC"], "Loans and advances",
     "not for trends", "Part-year, all entities together. Includes FPC complaints, like RBI's later merge"),
    ("All entities (RB-IOS)", ["Failure to meet commitments/ Non- adherence to BCSBI Codes", "Others"],
     "Other products and services", "not for trends",
     "Part-year, all entities together. Follows RBI's later merge of these grounds into Others"),
    ("All entities (RB-IOS)", ["Mobile / electronic banking"], "Mobile / electronic banking", "not for trends", "Part-year, all entities"),
    ("All entities (RB-IOS)", ["ATM / Debit Cards"], "ATM / debit cards", "not for trends", "Part-year, all entities"),
    ("All entities (RB-IOS)", ["Deposit Accounts related"], "Deposit accounts", "not for trends", "Part-year, all entities"),
    ("All entities (RB-IOS)", ["Credit Cards"], "Credit cards", "not for trends", "Part-year, all entities"),
    ("All entities (RB-IOS)", ["Pension payments"], "Pension", "not for trends", "Part-year, all entities"),
    ("All entities (RB-IOS)", ["Remittances"], "Remittances", "not for trends", "Part-year, all entities"),
    ("All entities (RB-IOS)", ["Para banking"], "Para banking (mis-selling)", "not for trends", "Part-year, all entities"),
    ("All entities (RB-IOS)", ["Notes and Coins"], "Notes and coins", "not for trends", "Part-year, all entities"),
]

PSP_GROUPS = {"OSDT", "NBPSPs", "PSOs/PSPs"}


def simple(name):
    """Lower case, letters and digits only: 'ATM/ Debit Cards' -> 'atmdebitcards'."""
    return "".join(ch for ch in name.lower() if ch.isalnum())


def rule_for(group, name):
    rule_group = "PSP" if group in PSP_GROUPS else group
    matches = [r for r in RULES if r[0] == rule_group and simple(name) in {simple(n) for n in r[1]}]
    if len(matches) != 1:
        raise ValueError(f"{len(matches)} rules match ({group}, {name!r}): every name needs exactly one")
    return matches[0]


def main():
    extracted = pd.concat(pd.read_csv(f) for f in sorted(glob.glob("data/extracted/*_category.csv")))
    cats = extracted[~extracted.is_group_total]
    pairs = (cats.groupby(["entity_group", "category_as_printed"]).report
             .agg(lambda s: ", ".join(sorted(set(s)))).reset_index())

    rows = []
    for _, p in pairs.iterrows():
        _, _, common, basis, note = rule_for(p.entity_group, p.category_as_printed)
        rows.append({
            "entity_group": p.entity_group,
            "category_as_printed": p.category_as_printed,
            "common_entity_group": COMMON_GROUP[p.entity_group],
            "common_category": common,
            "basis": basis,
            "notes": note,
            "found_in_reports": p.report,
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} mappings to {OUT}")


if __name__ == "__main__":
    main()
