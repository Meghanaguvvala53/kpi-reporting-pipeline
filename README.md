<p align="center">
  <img src="assets/header.svg" alt="kpi-reporting-pipeline" width="100%">
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11-2563EB?style=flat-square&logo=python&logoColor=white" alt="python"/>
  <img src="https://img.shields.io/badge/SQL-DuckDB-8b5cf6?style=flat-square&logo=duckdb&logoColor=white" alt="duckdb"/>
  <img src="https://img.shields.io/badge/KPIs-8%20metrics-14b8a6?style=flat-square" alt="kpis"/>
  <img src="https://img.shields.io/badge/tests-8%20passing-22c55e?style=flat-square" alt="tests"/>
  <img src="https://img.shields.io/badge/schedule-weekly-f59e0b?style=flat-square" alt="schedule"/>
</p>

---

## Why

At Morgan Stanley and Goldman, the biggest time sink in reporting was not the analysis itself. It was refreshing the same Excel files every week, reformatting tables, and chasing down the right data. A reporting cycle that should take 30 minutes was taking hours because the pipeline was people, not code.

This project automates that loop. SQL views define the KPIs once. Python pulls the results, builds an interactive dashboard, generates the formatted Excel report, and produces a ready-to-send email digest. The whole thing runs on a timer. Changing a KPI definition means editing one SQL view, not hunting through formula cells.

---

## Architecture

<p align="center">
  <img src="assets/architecture.svg" alt="pipeline architecture" width="100%">
</p>

---

## KPIs computed

| Metric | View | What it shows |
|---|---|---|
| Monthly revenue + gross profit | `v_monthly_revenue` | Top-line performance with margin trend |
| MoM growth + rolling 4M avg | `v_mom_growth` | Growth momentum, smoothed for noise |
| Customer churn rate | `v_customer_kpis` | Monthly churn %, leading retention signal |
| Revenue per customer | `v_revenue_per_customer` | Monetization efficiency over time |
| Product category mix | `v_product_mix` | Revenue share and discount by category |
| Top 10 customers | `v_top_customers` | Concentration risk and key account view |
| Segment performance | `v_segment_performance` | Enterprise vs mid-market vs SMB split |

---

## Outputs

Three things get generated on every run:

**`output/kpi_dashboard.html`** - self-contained Plotly dashboard. Six charts: monthly revenue bars, MoM growth with rolling average, churn rate trend, revenue per customer, product mix donut, and segment comparison. Open in any browser, no server.

**`output/kpi_report_YYYY-MM-DD.xlsx`** - three-sheet Excel workbook with KPI summary card, full monthly breakdown with conditional formatting, and top customer table.

**`output/email_digest_YYYY-MM-DD.html`** - styled HTML email with four headline KPI cards and last-3-months table. Paste into any email client.

---

## Quick start

```bash
pip install -r requirements.txt

python seed_data.py    # generate sample data (300 customers, 1,378 sales)
python run.py          # build dashboard + Excel + email digest

# or run on a weekly schedule
python run.py --watch
```

Open `output/kpi_dashboard.html` in a browser to see the full dashboard.

Tests (no network, no credentials needed):

```bash
pytest
```

---

## Challenges

**The SQL comment stripping broke the view loader.** The metrics file used `-- comment` blocks between statements, and splitting on semicolons then filtering `startswith("--")` was stripping entire statements that happened to start with a comment line. Fixed by stripping comment lines per-statement before checking whether there was real SQL left, not before splitting.

**Empty strings vs NULL for optional dates.** The `churn_date` column had empty strings for non-churned customers. DuckDB inferred the column as DATE from the valid values, then crashed comparing a DATE to an empty string. The clean fix was writing `None` from the seeder (which becomes NULL in the CSV) and using `IS NOT NULL` in the view, rather than fighting the type inference.

**Defining "active customer" consistently.** The churn rate view counts customers who appear in sales that month as active, and customers with a churn date in that month as churned. These are not the same set. A customer can be both active and churning in the same month. Getting the denominator right in the churn rate calculation took a couple of iterations against known test data.

---

## Stack

Python, DuckDB, SQL, Pandas, Plotly, OpenPyXL
