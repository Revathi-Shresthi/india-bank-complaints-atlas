# Data issues log

Things found in the RBI reports while extracting them. Each one gives the report, table and page. This log feeds the README's "Data caveats" section.

## 1. Reporting periods are not all 12 months
- 2018-19 and 2019-20: July–June. 2020-21: July 2020–March 2021 (9 months). From 2021-22: April–March.
- Source: the cover page of each report. See SOURCES.md.

## 2. 2021-22 crosses the scheme change
- The 2023-24 report, Appendix 1.6 (PDF p38) and Appendix 1.4 (PDF p36), says the 2021-22 figures cover four schemes (BOS, OSNBFC, OSDT and RB-IOS 2021) and are "not strictly comparable due to structural changes in the Ombudsman framework of RBI w.e.f. November 12, 2021".
- In our CSVs, every 2021-22 row has this in its `note` column.

## 3. Two appendices split the 2021-22 total differently
Both come from the 2023-24 report, and both add up to the stated total of 3,04,496:

| Entity group | Appendix 1.6 (PDF p38) | Appendix 1.4 (PDF p36) |
|---|---|---|
| Banks | 2,68,085 | 2,68,048 (sum of the 7 bank types) |
| NBFCs | 33,314 | 22,317 |
| PSOs/PSPs (NB-PSP) | 3,097 | 3,040 |
| Others | not shown | 11,091 |

Appendix 1.6 has no "Others" for 2021-22, so it seems to have placed those complaints in the NBFC and bank groups. The report doesn't explain the difference.
**What we do:** keep each appendix's numbers as printed, with its own `source_table`. We don't compare entity-group shares between the two appendices for 2021-22.

## 4. Complaints outside the four entity groups
Appendix 1.6 leaves out complaints against entities not covered by RB-IOS. Its footnote gives the count: 657 in 2023-24 (2023-24 report, p38) and 654 in 2024-25 (2024-25 report, p41). Appendix 1.4's "Others" row adds the Local Area Banks to these: 7 in 2023-24 and 10 in 2024-25, giving 664 each year. So the group totals in Appendix 1.6 add up to slightly less than the stated total. The tests check that the gap is exactly the footnote figure.

## 5. Chart totals and appendix totals differ
In the 2024-25 report, Chart 1.7 (p22) includes the out-of-scheme complaints and Appendix 1.6 leaves them out. For loans, the chart shows 86,670 and Appendix 1.6 adds up to 86,397. Use the appendix figures.

## 6. Names change between reports
- "PSOs/PSPs" (2023-24) is called "NBPSPs" in 2024-25.
- "Opening/Operation of Deposit accounts" became "Deposit Accounts related", and "Pension related" became "Pension payments".
- For NBFCs, the 2023-24 report has "Loans and Advances" plus "Other products and services". The 2024-25 report splits "Other" into "Credit Cards" plus "Others", and the figures add up exactly (tested).
- All of these go into `category_mapping.csv`.

## 7. Revisions between reports
2022-23 and 2023-24 appear in both the 2023-24 and the 2024-25 report. Every Appendix 1.6 figure for those years is the same in both reports (`tests/test_category_across_reports.py`), so there are no revisions so far.

## 8. 2018-19: two schemes, two category tables
- Banking (BOS 2006): Table 1, PDF p18. NBFCs (Ombudsman Scheme for NBFCs 2018): Table 11, PDF p30. The years run July–June.
- The NBFC scheme started in Feb 2018, so its 2017-18 column covers about 4 months (summary, PDF p9). Every 2017-18 NBFC row is flagged in `note`.
- The BOS shares are a % of all BOS complaints, which is the same as the group total here.

## 9. Old categories describe what went wrong; new categories describe the product
This is the main problem for `category_mapping.csv`.
- Before 2021 (BOS), many categories describe **what the bank did wrong**, whatever the product:
  - "Non-observance of Fair Practice Code" (19% in 2018-19)
  - "Failure to Meet Commitments" (7%)
  - "Levy of Charges without Prior Notice" (4%)
  - "Non-adherence to BCSBI Codes" (3%)
  - "DSAs and Recovery Agents"
  - "Others" (14%)
  - "Out of Purview of BO Scheme" (3%)
- From 2022-23 (RB-IOS), every category is a **product**: loans, deposits, mobile banking, cards and so on.
- So in 2018-19 about half of all complaints sit in categories that have no product to map to. For example, a "Fair Practice Code" complaint could be about a loan or a deposit.
- **What we can do:** compare product categories that exist in both systems (ATM/Debit Cards, Credit Cards, Mobile/Electronic Banking, Deposit Accounts, Loans and Advances, Pension, Remittances, Para-banking, Notes and Coins). Map everything else to "Not comparable (conduct-based ground)". Report trends in counts, not shares, for those product categories. Even then, a jump at the scheme change is partly reclassification. Example: Loans and Advances is only 3.9% of bank complaints in 2018-19 but 21.7% in 2024-25. Much of that is complaints moving out of the Fair Practice Code category, not more loan problems.

## 10. Grounds added in July 2017
"Mobile / Electronic Banking" and "Para-Banking" (mis-selling) became BOS grounds in July 2017 (PDF p21). The report prints "-" for them in 2016-17. We store an empty value with a note, not 0.

## 11. NBFC "Other Categories" falls from 125 to 8
Table 11 (PDF p30) shows "Other Categories" at 125 in 2017-18 and 8 in 2018-19. It's extracted correctly, and both columns add up to their totals. The report doesn't explain the drop, but it's probably a change in how complaints were classified in the scheme's first months. We just note it; don't read it as a trend.

## 12. 2019-20: three schemes, three category tables
- BOS: Table 2.2 (PDF p27-28). NBFCs: Table 3.4 (PDF p44-45). Digital transactions (OSDT): Table 4.5 (PDF p54), 2019-20 only. The years run July–June. The page offset is +17.
- The OSDT categories describe the channel: UPI/BBPS/Bharat QR, mobile/electronic fund transfers, PPIs, wrong-beneficiary transfers. They overlap with BOS "Mobile / electronic banking", but the complaints are against non-bank system participants, not banks. Keep them as a separate entity group ("OSDT"). In RB-IOS reports the closest group is "PSOs/PSPs" / "NBPSPs".

## 13. RBI error: wrong NBFC percentages in 2019-20 Table 3.4
In Table 3.4 (PDF p44-45), the % printed for 2017-18 and 2018-19 is the count divided by the **2019-20** total (19,432), not by that year's own total. Example: 338 complaints of 675 in 2017-18 are printed as 1.74% (338/19,432) instead of 50.07%. The 2019-20 percentages are correct.
**What we do:** we leave those percentages empty and keep the printed value in `note`. A test confirms the claim for every row. Shares can be recomputed from the counts.

## 14. Revisions: 2018-19 report vs 2019-20 report
Every 2017-18 and 2018-19 figure in both category tables (BOS and NBFC) is the same in both reports. The category names change slightly (e.g. "Non-observance of Fair Practice Code" becomes "Non-observance of FPC"). The name pairs are in `tests/test_category_across_reports.py`.

## 15. Complaint volume jumped in 2019-20
BOS complaints rose 57.5% (1,95,901 to 3,08,630). NBFC complaints rose almost 5x (3,991 to 19,432). The online Complaint Management System (CMS) was launched in June 2019, at the start of this reporting year (executive summary, PDF p13). What the report says about it:
- **OSDT:** the report says "the main reasons for the increase included increased awareness regarding the Scheme due to various media campaigns conducted by Reserve Bank and the ease of lodging complaints through the CMS portal" (PDF p50).
- **BOS:** the report links the shift to online filing to "the ease in filing complaints on CMS" and to awareness campaigns (para 2.9, PDF p24). It does not directly give CMS as the reason for the 57.5% rise in volume.
**How to present it:** easier filing and awareness campaigns are likely part of the 2019-20 rise. That is RBI's own explanation for OSDT and a reasonable reading for BOS. Don't present the rise as purely more problems for customers, and quote the report's own words rather than going beyond them.

## 16. 2020-21: a 9-month report with a 12-month column
The report covers July 2020–March 2021 (9 months), when RBI moved its reporting year to April–March. Each category table (BOS Table 2.2 p28, NBFC Table 3.2 p38-39, OSDT Table 4.4 p46; page offset +20) has three columns:
- **2019-20** (July–June), repeated from the previous report.
- **2020-21 (Apr-Mar)**: a full 12 months, April 2020–March 2021. It overlaps 2019-20 by April–June 2020 (the report's footnote *).
- **2020-21 (Jul-Mar)**: the report's own 9-month period.

We store both 2020-21 columns, with these exact `year` labels.
**For trends:** use **2020-21 (Apr-Mar)** next to 2021-22 onwards, which all run April–March. Don't add 2019-20 and 2020-21 (Apr-Mar) together, because the April–June 2020 quarter would be counted twice. Comparing 2019-20 (Jul–Jun) with 2020-21 (Apr–Mar) is a comparison of two 12-month windows that overlap by one quarter. Flag it if you use it.

## 17. Revisions: 2019-20 report vs 2020-21 report
All 38 figures for 2019-20 (BOS, NBFC and OSDT categories and totals) are the same in both reports. Name changes are mostly capitals and spacing. There are three real renames: NBFC "Other categories" → "Others"; OSDT "Mobile/ Electronic fund transfers" → "Mobile/Electronic Fund Transfers / Mobile/Electronic Banking"; OSDT "Non-adherence of RBI guidelines to PPI" → "Prepaid Payment Instruments (PPI)".

## 18. Extra complaints not in the category tables (2020-21)
Table 2.5 (PDF p31) lists 4,789 extra BOS complaints, "received by email before July 1, 2020" or transferred from CEPCs, that were handled in 2020-21. Table 3.4 (PDF p40) lists 1,486 for NBFCs. They are **not** in the 2,73,204 / 26,957 received totals or in the category tables. Use the "received" totals for complaint counts, not the "handled" totals.

## 19. 2021-22: the scheme-change year
The old schemes (BOS, OSNBFC, OSDT) ran from April 1 to November 11, 2021. RB-IOS ran from November 12, 2021 to March 31, 2022. Page offset +20 (from page footers; the report's own contents list is one page off, which first misled us into using +21). Five category tables were extracted:

| Table | Covers | Period | Categories |
|---|---|---|---|
| Appendix 1.1 (PDF p81-83) | Banks, NBFCs, NBPSPs | full year Apr–Mar | old names |
| Table 2.4 (p42) | BOS | Apr 1–Nov 11 | old |
| Table 3.3 (p50) | OSNBFC | Apr 1–Nov 11 | old |
| Table 4.4 (p57-58) | OSDT | Apr 1–Nov 11 | old |
| Table 5.1 (p67) | RB-IOS, all entities together | Nov 12–Mar 31 | **new**, merged |

Totals reconcile exactly with Table 1.1 (PDF p23): 2,09,196 + 20,439 + 2,281 + 72,580 = **3,04,496** = Appendix 1.1 grand total.

**Use Appendix 1.1 for the 2021-22 full year.** It is the only full-year 2021-22 category table.

**Appendix 1.1 regrouped complaints.** Appendix 1.1 shares the 72,580 RB-IOS complaints out among the groups: Banks +58,889, NBFCs +12,875, NBPSPs +816 (tested). But for 12 categories the full-year figure is *smaller* than the April–November figure in the scheme's own table. For example, Non-observance of FPC is 24,446 for the full year against 25,033 for April–November alone. The full list is pinned in `tests/test_2021_22_category.py`. So when RBI built Appendix 1.1, complaints were moved between categories, not just added up. Totals per group are reliable; individual categories for 2021-22 are less so. The report itself says 2021-22 is "not strictly comparable".

**Table 5.1 already uses the new merged categories.** For example "Loans and advances including Non-observance of FPC" and "Failure to meet commitments/ Non-adherence to BCSBI Codes". It covers all entities together, with no split by group.

**CRPC:** the report says that besides the 3,04,496, "1,13,688 complaints were closed at CRPC during 2021-22 under RB-IOS" (the central receipt and processing centre). These are not in any category table. The same issue will appear in every RB-IOS year (CRPC figures are in Table 1.1 of later reports too).

## 20. How the 2023-24 report merges 2021-22 categories (tested)
The 2023-24 report (Appendix 1.6) shows 2021-22 in new categories. Its figures equal sums of Appendix 1.1 categories from the 2021-22 report:
- Banks "Other products and services" (1,03,075) = Non-observance of FPC + Failure to meet commitments + Levy of charges + BCSBI codes + DSAs/recovery agents + Out of purview + Others.
- NBFC "Loans and Advances" (18,729) = "Loans & Advances related / Non-adherence to FPC".
- PSOs/PSPs "Mobile / electronic banking" (2,160) = "Mobile/Electronic Fund Transfers / Mobile/Electronic Banking" (1,209) + "Fund Transfers/ UPI/ BBPS/ Bharat QR Code" (951).
- The product categories (ATM, credit cards, deposits, loans, mobile banking, pension, remittances, para banking, notes and coins) map one to one.

This is RBI's own mapping from old to new categories, so `category_mapping.csv` can follow it and cite it, rather than relying on our own judgement.

## 21. 2022-23: the category table is in Chapter 1
Table 1.5 (PDF p22-23, offset +13) has 2020-21, 2021-22 and 2022-23, all April–March, in the new RB-IOS category names. The report's note: "The data for the three years is not strictly comparable as the complaints received from November 12, 2021 to March 31, 2022 and FY 2022-23 exclude the complaints handled at CRPC." This is carried in every row's `note`.
- **Totals:** the groups add up exactly to Table 1.1's Sub Total for 2020-21 (3,82,292) and 2021-22 (3,04,496). For 2022-23 they come to 488 less than 2,34,690. This report has no footnote for it, but 488 is the 2022-23 "Others" figure in the 2024-25 report's Appendix 1.4 (entities outside the four groups).
- **RBI re-sorted 2020-21 into new categories** (tested against the 2020-21 report):
  - Bank "Others" 1,57,712 (46% of bank complaints) = the seven old conduct-based grounds.
  - PSOs/PSPs "Mobile/Electronic" 2,599 = OSDT mobile/electronic transfers 824 + UPI/BBPS/QR 1,775.
  - NBFC "Loans & Advances related / Non-adherence to FPC" = old NBFC "Non-adherence to FPC".
  - The nine product categories match one to one.

## 22. 2025-26: same layout as 2024-25
Appendix 1.5 (PDF p33-34, offset +14) is built exactly like the 2024-25 Appendix 1.6, so `extract_2025_26_category.py` reuses the 2024-25 parser. Groups + 767 not-covered complaints (footnote) = 3,67,855 (Table 1.1, PDF p16). 2023-24 and 2024-25 figures are unchanged from the 2024-25 report.

## 23. The old-to-new category mapping is now fully backed by RBI's own figures
Two separate reports (2022-23 for 2020-21, and 2023-24 for 2021-22) re-sorted old categories into new ones in the same way. So `category_mapping.csv` can map:
- the 9 product categories one to one;
- the 7 conduct-based grounds → "Other products and services" / "Others";
- OSDT mobile transfers + UPI/BBPS/QR → PSOs/PSPs "Mobile/electronic";
- NBFC FPC → NBFC "Loans and advances".

Each line can cite the report and table where RBI itself did the merge. The one gap is the years **before** 2020-21: RBI never re-sorted 2016-17 to 2019-20 itself. Applying the same mapping to them is our choice, made consistently, and should be stated as such.

## 24. Category mapping (`data/category_mapping.csv`)
Built by `src/build_category_mapping.py`. All 109 printed (entity group, category) names map to a common set:
- **Banks:** Loans and advances, Deposit accounts, Mobile / electronic banking, Credit cards, ATM / debit cards, Remittances, Para banking (mis-selling), Pension, Notes and coins, Other products and services.
- **NBFCs:** Loans and advances, Other products and services.
- **Payment system participants** (OSDT / NBPSPs / PSOs/PSPs): Mobile / electronic banking, Other products and services.
- **Credit Information Companies:** Loans and advances, Credit cards, Other products and services.

Each row has a `basis` (same category / RBI merge / rollup / not for trends) and a `notes` column with the evidence.
**Validation:** 117 (year, group, category) figures are printed in two or more reports, 76 of them in three. After mapping, every one agrees exactly across reports, old and new names alike (`tests/test_category_mapping.py`). A deliberately wrong rule (Failure to meet commitments → Loans) makes that test fail.
**Limits, to state in the README:**
1. Before 2020-21, the mapping is our extension of RBI's rule, not RBI's own re-sorting.
2. Before RB-IOS, complaints about a product made under a conduct ground sit in "Other". So the bank product categories probably look smaller before 2021-22 than a like-for-like count would. Any growth across 2021-22 is partly reclassification.
3. NBFC credit cards are rolled into "Other" to keep one series. The split from 2024-25 onwards stays in `data/extracted`.

## 25. Bank-group tables (complaints by entity group)
Extracted from 7 reports (`src/extract_entity_groups.py`). **Source rule:** each year comes from the *latest* report that prints it, because later reports split groups more finely. 58 (year, group) figures appear in more than one report, and all agree (tested).
- **Scope changes:**
  - 2018-19 (and the 2016-17 to 2019-20 columns of the 2018-19 and 2019-20 reports) cover the **Banking Ombudsman Scheme only**. "Others" there means entities not covered by BOS.
  - From 2019-20 (2021-22 report, Table 1.5) the tables cover **all schemes**, and "Others" covers entities outside every scheme.
  - So 2018-19 vs 2019-20 is comparable for bank groups but **not** for "Others", and there is no all-scheme NBFC figure for 2018-19.
- **Group splits:**
  - Public sector banks are split into SBI and Nationalised banks only in the old BOS reports.
  - Payments banks vs Small finance banks, and RRBs vs Urban co-op banks, are split only from 2021-22 (2023-24 report onwards).
  - `series_group` keeps one consistent group for every year.
- **SBI Cards:** the 2021-22 public sector bank figure "includes complaints received against SBI Cards which was included under BOS until the launch of RB-IOS" (2021-22 report, Table 1.5 footnote).
- **Naming:** the 2025-26 report calls urban co-operative banks "Co-operative Banks". The 2023-24 and 2024-25 figures are identical to "Urban Co-op. Banks" in earlier reports.

## 26. Complaint conversion ratio
Definition (2022-23 report, para 1.24): complaints received against a bank group at the ORBIOs as a proportion of all complaints that bank group received from its customers. **Lower is better.**
- It is published only as **chart labels** (2021-22 Chart 1.9, 2022-23 Chart 1.6, 2023-24 Chart 1.10, 2024-25 Chart 1.12). It covers 2020-21 to 2024-25, for 5 bank groups. The **2025-26 report does not publish it.**
- **How it was read:** the labels are rotated (the text comes out backwards) or printed one character per line. `src/extract_conversion_ratio.py` rebuilds each label from the character positions, and assigns labels to bank groups and years by their left-to-right order.
- **How it was checked:**
  - all 55 values agree wherever a year is printed in 2–3 reports;
  - label heights rise with the values;
  - the reports' own text ("all bank groups improved/declined except Small Finance Banks") matches the numbers for 2021-22, 2022-23 and 2024-25.
- **Limit:** RBI does not publish the denominators (complaints received by the banks themselves), so the ratio cannot be recomputed or checked against counts.

## 27. Page-number check
All printed page numbers are now checked against the footer of every cited PDF page (`tests/test_source_pages.py`). The check found that the 2021-22 report's contents list is one page off. Our first 2021-22 extraction had used it, so its printed page numbers were one too low. They are fixed (offset +20).
