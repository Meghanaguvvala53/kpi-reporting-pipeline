"""
KPI engine. Loads the CSV data into DuckDB, creates the metric views,
and returns each KPI as a clean DataFrame. Pure functions throughout
so the dashboard and Excel export both call the same data layer.
"""

import duckdb
import pandas as pd
from pathlib import Path

DATA  = Path(__file__).parent / "data"
SQL   = Path(__file__).parent / "sql" / "metrics.sql"
DB    = ":memory:"


def _exec_sql_file(con: duckdb.DuckDBPyConnection, path: Path):
    """Execute a SQL file, stripping comment lines before splitting on semicolons."""
    raw = path.read_text()
    for stmt in raw.split(";"):
        lines = [l for l in stmt.splitlines() if not l.strip().startswith("--")]
        clean = "\n".join(lines).strip()
        if clean:
            con.execute(clean)


def get_connection() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect(DB)

    for table in ("sales", "customers", "products"):
        path = DATA / f"{table}.csv"
        if not path.exists():
            raise FileNotFoundError(f"{path} not found. Run seed_data.py first.")
        con.execute(f"CREATE TABLE {table} AS SELECT * FROM read_csv_auto('{path}')")

    _exec_sql_file(con, SQL)
    return con


def fetch_all_kpis(con: duckdb.DuckDBPyConnection) -> dict[str, pd.DataFrame]:
    return {
        "monthly_revenue":     con.execute("SELECT * FROM v_monthly_revenue").df(),
        "mom_growth":          con.execute("SELECT * FROM v_mom_growth").df(),
        "customer_kpis":       con.execute("SELECT * FROM v_customer_kpis").df(),
        "revenue_per_cust":    con.execute("SELECT * FROM v_revenue_per_customer").df(),
        "product_mix":         con.execute("SELECT * FROM v_product_mix").df(),
        "top_customers":       con.execute("SELECT * FROM v_top_customers").df(),
        "segment_performance": con.execute("SELECT * FROM v_segment_performance").df(),
    }


def headline_kpis(kpis: dict[str, pd.DataFrame]) -> dict:
    mr  = kpis["monthly_revenue"]
    mom = kpis["mom_growth"]
    ck  = kpis["customer_kpis"]
    return {
        "ytd_revenue":       round(mr["total_revenue"].sum(), 1),
        "ytd_gross_profit":  round(mr["gross_profit"].sum(), 1),
        "avg_gross_margin":  round(mr["gross_margin_pct"].mean(), 1),
        "latest_mom_growth": round(mom["mom_growth_pct"].dropna().iloc[-1], 1),
        "avg_churn_rate":    round(ck["churn_rate_pct"].mean(), 1),
        "total_transactions":int(mr["transaction_count"].sum()),
        "peak_revenue_month":mr.loc[mr["total_revenue"].idxmax(), "month"],
    }
