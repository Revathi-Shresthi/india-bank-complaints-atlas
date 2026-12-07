# India Bank Complaints Atlas

**What Indian bank customers complain about, which complaints are rising, and how bank groups compare. Built from eight years of RBI Ombudsman annual reports.**

The Reserve Bank of India publishes an annual report on its Ombudsman Scheme(s), but only as PDFs, and the tables change shape, names and scope from year to year. This project:

1. **Extracts** the complaint tables from eight reports (2018-19 to 2025-26) into CSV.
2. **Validates** every table against totals stated elsewhere in the same report, and against the other reports that print the same year.
3. **Harmonises** complaint categories across the November 2021 scheme change, following RBI's own re-sorting where RBI published one.
4. **Loads** a small PostgreSQL star schema and answers the questions in SQL.

Every number keeps its source: report, table and page.

## Data produced

| File | What it holds |
|---|---|
| `data/clean/category_complaints.csv` | Complaints received at RBI Ombudsman offices by year, entity group (banks, NBFCs, payment system participants, credit information companies) and complaint category, 2018-19 to 2025-26 |
| `data/clean/entity_group_complaints.csv` | Complaints by bank / entity group (public sector, private, foreign, payments, small finance, RRBs, co-operative banks, NBFCs, ...), 2018-19 to 2025-26 |
| `data/clean/conversion_ratio.csv` | Complaint conversion ratio by bank group, 2020-21 to 2024-25 |
| `data/category_mapping.csv` | How each category name printed in a report maps to the common categories, with the evidence for each rule |
| `data/extracted/` | Raw extractions, one file per report or table type, before any mapping |

Column definitions are in [`docs/data_dictionary.md`](docs/data_dictionary.md). The source reports are in [`SOURCES.md`](SOURCES.md).

## Findings so far

Counts are complaints received at the RBI Ombudsman offices (ORBIOs). They are **not** adjusted for the number of customers or accounts, so a rise in complaints is not by itself evidence of worse service. The fairest comparisons are within the RB-IOS years, 2022-23 to 2025-26.

1. **Credit card complaints grew fastest.** Against banks, they rose from 24,549 (2022-23) to 54,450 (2025-26), +122%. Their share of bank complaints went from 12.5% to 18.7%. (`sql/01_category_growth.sql`)
2. **ATM / debit card complaints fell the most.** They went from 28,635 to 16,168 (−44%), and their share from 14.6% to 5.6%. The decline was already visible before the scheme change, though the earlier years are not strictly comparable.
3. **Loans and deposit accounts are now the two largest bank categories.** Together they are 43% of bank complaints in 2025-26. NBFC loan complaints rose from 18,657 to 45,909 (+146%).
4. **Private sector banks now receive the largest share of complaints against banks:** 49.3% in 2025-26, up from 37.5% in 2022-23. Public sector banks fell from 51.9% to 39.8%. (`sql/02_bank_groups.sql`)
5. **Conversion ratio, 2024-25** (complaints escalated to the Ombudsman as a share of complaints the bank group received; lower means fewer escalations):

   | Bank group | Ratio |
   |---|---|
   | Public sector banks | 1.61% |
   | Payments banks | 1.75% |
   | Private sector banks | 3.77% |
   | Small finance banks | 4.45% |
   | Foreign banks | 4.58% |

   Small finance banks are the only group whose ratio rose in each year shown: 1.66% → 1.78% → 2.00% → 3.32% → 4.45%. RBI's own report text notes the same exception.

## Data caveats

The full log, with page references, is in [`docs/data_issues.md`](docs/data_issues.md). The most important points:

- **The scheme changed on 12 November 2021.** Before it, three separate schemes (banks, NBFCs, digital transactions) each had their own list of complaint grounds. After it, one integrated scheme (RB-IOS 2021) uses product-based categories. RBI says the years around the change are "not strictly comparable". Every row in the clean tables has a `vs_previous_year` flag saying whether comparing it with the year before is fair, and if not, why not.
- **The old and new categories are built differently.** Before 2021, about half of bank complaints (51% in 2018-19) were filed under grounds that are not a product. About a third were conduct grounds describing what went wrong ("Non-observance of Fair Practice Code", "Failure to meet commitments", "Levy of charges without prior notice", and so on); the rest were "Others" and "Out of purview". The mapping puts these into "Other products and services", as RBI itself did when it re-sorted 2020-21 and 2021-22. A consequence: product categories look smaller before 2021-22 than a like-for-like count would.
- **Reporting periods changed.** 2018-19 and 2019-20 run July–June. The 2020-21 report covers 9 months, but also prints a 12-month April–March column, which is the one used here. That column overlaps 2019-20 by one quarter. From 2021-22 every year runs April–March.
- **What is counted changed.** From November 2021, complaints closed at RBI's central receipt centre (CRPC) without reaching an Ombudsman office are excluded from the office counts. These tables count complaints received at the Ombudsman offices only.
- **In 2021-22, RBI moved complaints between categories** when it combined the old schemes with RB-IOS. Group totals for 2021-22 are reliable; individual categories less so.
- **Errors in the source:** RBI printed wrong percentages in one 2019-20 table (NBFC shares divided by the wrong year's total). The 2021-22 report's contents list is one page off. Both were caught by the validation tests and are handled as described in the log.
- **The conversion ratio** exists only as chart labels (read from character positions in the PDF), covers five bank groups, and is not in the 2025-26 report. RBI does not publish the denominators.

## How it was validated

`pytest` runs about 300 checks:
- Every extracted table adds up to its printed totals.
- Those totals match figures stated in other tables of the same report.
- Every year printed in more than one report has identical values in each.
- After mapping, old and new category names give identical totals for the years RBI re-sorted.
- Every printed page number matches the page footer.
- The PostgreSQL database matches the CSVs.

Deliberately corrupting one number makes the tests fail.

## How to reproduce

Requires Python 3.13 and, for the database step, Docker Desktop.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

1. **Download the reports.** Save the eight PDFs listed in `SOURCES.md` into `data/raw_pdfs/` as `ombudsman_<year>.pdf`. RBI's file server blocks automated downloads, so this step is manual.
2. **Rebuild every data file and run the tests:**
   ```
   .venv\Scripts\python run_pipeline.py
   ```
3. **Database (optional).** Copy `.env.example` to `.env` and set a password, then:
   ```
   docker compose up -d
   .venv\Scripts\python run_pipeline.py --load
   docker compose exec db psql -U atlas -d complaints_atlas -f /sql/01_category_growth.sql
   docker compose exec db psql -U atlas -d complaints_atlas -f /sql/02_bank_groups.sql
   docker compose stop
   ```

## Project structure

```
data/raw_pdfs/        RBI report PDFs (not committed; see SOURCES.md)
data/extracted/       raw CSVs extracted from the PDFs
data/clean/           tidy, harmonised tables
data/category_mapping.csv
src/                  extraction, mapping, tidy and load scripts (one job per script)
tests/                validation tests (pytest)
sql/                  schema (00) and analysis queries (01, 02, ...)
docs/                 data dictionary, data issues log, table inventory
run_pipeline.py       runs every step in order
docker-compose.yml    local PostgreSQL 17
```

## Status

Done:
- complaint categories (2018-19 to 2025-26)
- bank / entity groups (2018-19 to 2025-26)
- conversion ratio (2020-21 to 2024-25)

Not yet:
- state / UT complaints, and adjusting them for population or accounts
- mode of receipt
- rural vs urban
- turnaround time
- cost of handling a complaint
- the Quarto report

## Source, attribution and licence

All figures are from the **Reserve Bank of India**, *Annual Report of the Ombudsman Scheme(s)*, 2018-19 to 2025-26, Consumer Education and Protection Department (https://www.rbi.org.in). This is an independent project. It is not produced or endorsed by RBI. Please credit RBI as the source of the data when reusing it.

The **code** (scripts, tests, SQL) is released under the [MIT License](LICENSE). The MIT licence does not cover the RBI reports or the figures taken from them: those remain RBI's, so credit RBI as above.
