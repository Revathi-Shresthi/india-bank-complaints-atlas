# Data dictionary

## `data/clean/category_complaints.csv`

Complaints received at the RBI Ombudsman offices (OBOs / ORBIOs), by year, entity group and complaint category, 2018-19 to 2025-26. There is one row per (year, entity_group, dimension_value). Source: Reserve Bank of India, Annual Reports of the Ombudsman Scheme(s). See `SOURCES.md`.

| Column | Meaning |
|---|---|
| `year` | Report year, e.g. `2024-25`. |
| `period_start`, `period_end` | The dates the figures cover. 2018-19 and 2019-20 run July–June. From 2020-21 they run April–March. |
| `months` | Length of the period. Always 12 here. For 2020-21 we use the 12-month April–March column, not the report's own 9-month period. |
| `scheme_era` | Which ombudsman scheme(s) applied: separate schemes, transition (2021-22), or RB-IOS 2021. |
| `entity_group` | Who the complaint was against: `Banks`, `NBFCs`, `Payment system participants` (called OSDT, NBPSPs or PSOs/PSPs in different reports), or `Credit Information Companies` (from 1 Sep 2022). |
| `dimension` | Always `complaint category` in this file. |
| `dimension_value` | Common complaint category, from `data/category_mapping.csv`. |
| `metric` | Always `complaints received at ORBIOs`. |
| `value` | Number of complaints. |
| `vs_previous_year` | Whether comparing this row with the same group and category one year earlier is fair. `comparable`, `not comparable: <reason>`, or `no previous year in this dataset`. |
| `source_report` | The annual report the figure was taken from. |
| `source_table` | Table or appendix in that report. |
| `source_page` | PDF page(s) of the table, `;`-separated if more than one. |
| `source_page_printed` | The same pages, as numbered at the bottom of the printed report. |
| `printed_categories` | The category rows as printed in the report that were added together to make this row. |

**Not included:**
- **Group totals.** Sum the rows for a group to get its total; tests confirm these sums match RBI's printed totals.
- **Complaints against entities outside the four groups.** For example 654 in 2024-25 (the footnotes of each report's category appendix).
- **Complaints closed at the central receipt centre (CRPC)** without going to an Ombudsman office.

So the sum of this table is a little below each report's headline ORBIO total, and far below the total including CRPC.

**Before comparing years, read:** `docs/data_issues.md`, especially items 9 (old grounds vs new product categories), 16 (2020-21 periods), 19 (2021-22 regrouping) and 24 (mapping limits).

## `data/clean/entity_group_complaints.csv` and `data/clean/conversion_ratio.csv`

Same columns as the category table, with these differences:

| Column | Meaning |
|---|---|
| `entity_group` | Finest group name available that year, e.g. `Small finance banks`, `SBI`. |
| `series_group` | A group that exists in every year, for trends. For example `Public sector banks` (SBI and nationalised banks are separate only in 2018-19) and `Payments and small finance banks` (separate only from 2021-22). |
| `sector` | `Banks`, `NBFCs`, `Payment system participants`, `Credit Information Companies` or `Others`. |
| `dimension` | Always `entity group`. |
| `metric` | `complaints received at ORBIOs`, or `complaint conversion ratio (%)`: complaints against a bank group at the ORBIOs as a % of all complaints that bank group received from its customers. Lower means fewer complaints escalated. |
| `printed_as` | The group name as printed in the report. |

**Source rule:** each year comes from the latest report that prints it, which has the finest group split.
- 2018-19 entity-group figures cover the Banking Ombudsman Scheme only (banks plus "Others").
- The conversion ratio covers 2020-21 to 2024-25 for five bank groups. The 2025-26 report does not publish it.

## `data/category_mapping.csv`

| Column | Meaning |
|---|---|
| `entity_group`, `category_as_printed` | The group and category name exactly as extracted from a report. |
| `common_entity_group`, `common_category` | What they map to. |
| `basis` | `same category` (only the wording differs), `RBI merge` (RBI itself puts this into the common category in a later report; the note cites where), `rollup` (we combine a finer split to keep one series), `not for trends` (a part-year table with no entity-group split). |
| `notes` | Evidence and caveats for the rule. |
| `found_in_reports` | Reports in which this printed name appears. |

## `data/extracted/*.csv`

Raw extractions, one file per report, before any mapping. Columns: `report, year, entity_group, category_as_printed, is_group_total, complaints, share_of_group_pct, note, source_table, source_page_pdf, source_page_printed`. An empty `complaints` means the report printed "-" for something that did not apply that year (see `note`). It never means zero.
