"""Tests for the KPI engine. Uses in-memory DuckDB seeded with known data."""

import sys
import pytest
import duckdb
import pandas as pd
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kpis import headline_kpis


def make_test_connection():
    """Build a minimal in-memory DuckDB with known data."""
    con = duckdb.connect(":memory:")

    con.execute("""
        CREATE TABLE sales (
            sale_id VARCHAR, sale_date DATE, customer_id VARCHAR,
            product_id VARCHAR, product_name VARCHAR, category VARCHAR,
            quantity INTEGER, unit_price DOUBLE, discount_pct DOUBLE,
            revenue DOUBLE, cost DOUBLE
        )
    """)
    con.execute("""
        INSERT INTO sales VALUES
        ('S001','2024-01-15','C001','P1','Prod A','Analytics',2,100,0,200,80),
        ('S002','2024-01-20','C002','P2','Prod B','Automation',1,300,0,300,120),
        ('S003','2024-02-10','C001','P1','Prod A','Analytics',3,100,0,300,120),
        ('S004','2024-02-14','C003','P3','Prod C','Security', 2,200,0.1,360,144),
        ('S005','2024-03-05','C002','P2','Prod B','Automation',1,300,0,300,120)
    """)
    con.execute("""
        CREATE TABLE customers (
            customer_id VARCHAR, name VARCHAR, segment VARCHAR,
            region VARCHAR, signup_date DATE, churn_date VARCHAR
        )
    """)
    con.execute("""
        INSERT INTO customers VALUES
        ('C001','Acme Corp','Enterprise','North America','2024-01-01',''),
        ('C002','Beta Inc','SMB','Europe','2024-01-05','2024-03-01'),
        ('C003','Gamma LLC','Mid-Market','APAC','2024-01-10','')
    """)
    con.execute("CREATE TABLE products (product_id VARCHAR, name VARCHAR, category VARCHAR, unit_price DOUBLE)")
    con.execute("INSERT INTO products VALUES ('P1','Prod A','Analytics',100),('P2','Prod B','Automation',300),('P3','Prod C','Security',200)")

    sql = Path(__file__).resolve().parents[1] / "sql" / "metrics.sql"
    for stmt in sql.read_text().split(";"):
        lines = [l for l in stmt.splitlines() if not l.strip().startswith("--")]
        clean = "\n".join(lines).strip()
        if clean:
            try:
                con.execute(clean)
            except Exception:
                pass

    return con


@pytest.fixture(scope="module")
def con():
    return make_test_connection()


def test_monthly_revenue_has_correct_rows(con):
    df = con.execute("SELECT * FROM v_monthly_revenue").df()
    assert len(df) == 3  # jan, feb, mar


def test_january_revenue_is_500(con):
    df = con.execute(
        "SELECT total_revenue FROM v_monthly_revenue WHERE month='2024-01'"
    ).df()
    assert abs(df["total_revenue"].iloc[0] - 500.0) < 0.1


def test_gross_profit_less_than_revenue(con):
    df = con.execute("SELECT * FROM v_monthly_revenue").df()
    assert (df["gross_profit"] < df["total_revenue"]).all()


def test_gross_margin_between_0_and_100(con):
    df = con.execute("SELECT * FROM v_monthly_revenue").df()
    assert (df["gross_margin_pct"] >= 0).all()
    assert (df["gross_margin_pct"] <= 100).all()


def test_product_mix_shares_sum_to_100(con):
    df = con.execute("SELECT * FROM v_product_mix").df()
    assert abs(df["revenue_share_pct"].sum() - 100.0) < 0.5


def test_top_customers_ordered_by_revenue(con):
    df = con.execute("SELECT * FROM v_top_customers").df()
    assert df["total_revenue"].is_monotonic_decreasing


def test_headline_kpis_keys_present(con):
    from kpis import fetch_all_kpis, headline_kpis
    # use a real connection with seeded data if available, else skip
    data_dir = Path(__file__).resolve().parents[1] / "data"
    if not (data_dir / "sales.csv").exists():
        pytest.skip("seed data not present")
    from kpis import get_connection
    real_con = get_connection()
    kpis = fetch_all_kpis(real_con)
    hdl  = headline_kpis(kpis)
    for key in ["ytd_revenue", "avg_gross_margin",
                "latest_mom_growth", "avg_churn_rate"]:
        assert key in hdl


def test_ytd_revenue_equals_sum(con):
    data_dir = Path(__file__).resolve().parents[1] / "data"
    if not (data_dir / "sales.csv").exists():
        pytest.skip("seed data not present")
    from kpis import get_connection, fetch_all_kpis, headline_kpis
    real_con = get_connection()
    kpis = fetch_all_kpis(real_con)
    hdl  = headline_kpis(kpis)
    direct = real_con.execute("SELECT SUM(revenue) FROM sales").fetchone()[0]
    assert abs(hdl["ytd_revenue"] - direct) < 0.1
