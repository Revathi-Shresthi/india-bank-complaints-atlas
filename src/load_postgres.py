"""Load the tidy tables in data/clean/ into PostgreSQL (star schema).

Files loaded:
  category_complaints.csv      complaints by year, entity group (sector level) and category
  entity_group_complaints.csv  complaints by year and entity group
  conversion_ratio.csv         complaint conversion ratio (%) by year and bank group

Steps:
1. Run sql/00_schema.sql: drop and recreate all tables (so re-running is safe).
2. Fill the dimension tables from the distinct values in the files.
3. Insert one fact row per file row, looking up the dimension ids.
4. Check: for each file, row count and total in the database equal the file.
Everything runs in one transaction: if any step fails, nothing is saved.

Run from the project folder (database must be running: docker compose up -d):
    .venv\\Scripts\\python src\\load_postgres.py
"""
from pathlib import Path

import pandas as pd

from db import connect

SCHEMA = Path("sql/00_schema.sql")
CLEAN = Path("data/clean")
FILES = ["category_complaints.csv", "entity_group_complaints.csv", "conversion_ratio.csv"]
CATCH_ALL = "Other products and services"


def read_all():
    frames = []
    for name in FILES:
        df = pd.read_csv(CLEAN / name)
        if "printed_categories" in df:                  # the category table
            df = df.rename(columns={"printed_categories": "printed_as"})
            df["series_group"] = df.entity_group       # sector-level groups:
            df["sector"] = df.entity_group             # all three levels are the same
        df["file"] = name
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def main():
    df = read_all()

    with connect() as conn, conn.cursor() as cur:   # one transaction
        cur.execute(SCHEMA.read_text(encoding="utf-8"))

        # --- dimensions ---
        years = (df[["year", "period_start", "period_end", "months", "scheme_era"]]
                 .drop_duplicates().sort_values("year"))
        assert not years.year.duplicated().any(), "a year has two different period definitions"
        for order, y in enumerate(years.itertuples(index=False), start=1):
            cur.execute(
                "INSERT INTO dim_year (year, period_start, period_end, months, scheme_era, year_order) "
                "VALUES (%s, %s, %s, %s, %s, %s)",
                (y.year, y.period_start, y.period_end, int(y.months), y.scheme_era, order))
        groups = df[["entity_group", "series_group", "sector"]].drop_duplicates()
        assert not groups.entity_group.duplicated().any(), "an entity group has two parents"
        for g in groups.sort_values("entity_group").itertuples(index=False):
            cur.execute("INSERT INTO dim_entity_group (entity_group, series_group, sector) "
                        "VALUES (%s, %s, %s)", (g.entity_group, g.series_group, g.sector))
        categories = df.loc[df.dimension == "complaint category", "dimension_value"].unique()
        for c in sorted(categories):
            cur.execute("INSERT INTO dim_category (category, is_product) VALUES (%s, %s)",
                        (c, c != CATCH_ALL))

        # --- facts ---
        for r in df.itertuples(index=False):
            category = r.dimension_value if r.dimension == "complaint category" else None
            cur.execute(
                """INSERT INTO fact_complaints
                   (year_id, entity_group_id, category_id, geography_id, dimension, metric, value,
                    vs_previous_year, source_report, source_table, source_page,
                    source_page_printed, printed_as)
                   VALUES ((SELECT year_id FROM dim_year WHERE year = %s),
                           (SELECT entity_group_id FROM dim_entity_group WHERE entity_group = %s),
                           (SELECT category_id FROM dim_category WHERE category = %s),
                           NULL, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
                (r.year, r.entity_group, category, r.dimension, r.metric, float(r.value),
                 r.vs_previous_year, str(r.source_report), r.source_table, str(r.source_page),
                 str(r.source_page_printed), r.printed_as))

        # --- check every file before committing ---
        for (dimension, metric), part in df.groupby(["dimension", "metric"]):
            cur.execute("SELECT count(*), sum(value) FROM fact_complaints "
                        "WHERE dimension = %s AND metric = %s", (dimension, metric))
            n, total = cur.fetchone()
            assert n == len(part), f"{dimension}/{metric}: loaded {n} rows, files have {len(part)}"
            # sum() comes back as a Decimal; compare rounded to 2 decimals
            assert round(float(total), 2) == round(part.value.sum(), 2), (dimension, metric)
            print(f"  {dimension:20} {metric:32} {n:4} rows")

    print(f"Loaded {len(df)} fact rows, {len(years)} years, {len(groups)} entity groups, "
          f"{len(categories)} categories")


if __name__ == "__main__":
    main()
