"""Checks that the PostgreSQL database matches the tidy CSVs in data/clean/.

Needs the database running (docker compose up -d) and loaded
(src/load_postgres.py). If the database is not reachable, these tests are
SKIPPED, so the rest of the suite still runs without Docker.
"""
import pandas as pd
import pytest

from load_postgres import read_all


@pytest.fixture(scope="module")
def cur():
    try:
        from db import connect
        conn = connect()
    except Exception as e:  # no .env, Docker not running, etc.
        pytest.skip(f"database not reachable: {e}")
    with conn, conn.cursor() as c:
        yield c
    conn.close()


@pytest.fixture(scope="module")
def tidy():
    return read_all()


def test_row_counts_and_totals_match_files(cur, tidy):
    for (dimension, metric), part in tidy.groupby(["dimension", "metric"]):
        cur.execute("SELECT count(*), sum(value) FROM fact_complaints "
                    "WHERE dimension = %s AND metric = %s", (dimension, metric))
        n, total = cur.fetchone()
        assert n == len(part), (dimension, metric)
        assert round(float(total), 2) == round(part.value.sum(), 2), (dimension, metric)


def test_dimensions(cur, tidy):
    cur.execute("SELECT year FROM dim_year ORDER BY year_order")
    assert [r[0] for r in cur.fetchall()] == sorted(tidy.year.unique())
    cur.execute("SELECT count(*) FROM dim_category WHERE NOT is_product")
    assert cur.fetchone()[0] == 1   # only 'Other products and services'
    cur.execute("SELECT count(*) FROM dim_entity_group")
    assert cur.fetchone()[0] == tidy.entity_group.nunique()


def test_every_value_matches_files(cur, tidy):
    cur.execute("""SELECT y.year, g.entity_group, f.dimension, f.metric,
                          coalesce(c.category, g.entity_group), f.value
                   FROM fact_complaints f JOIN dim_year y USING (year_id)
                   JOIN dim_entity_group g USING (entity_group_id)
                   LEFT JOIN dim_category c USING (category_id)""")
    db = pd.DataFrame(cur.fetchall(), columns=["year", "entity_group", "dimension", "metric",
                                               "dimension_value", "value_db"])
    merged = tidy.merge(db, on=["year", "entity_group", "dimension", "metric", "dimension_value"])
    assert len(merged) == len(tidy) == len(db)
    assert (merged.value.round(2) == merged.value_db.astype(float).round(2)).all()


def test_every_fact_has_a_source(cur):
    cur.execute("""SELECT count(*) FROM fact_complaints
                   WHERE source_report = '' OR source_table = '' OR source_page = ''""")
    assert cur.fetchone()[0] == 0
