-- KPI metric views. Each view answers one business question cleanly.
-- Built on top of the raw tables loaded from CSV.
-- DuckDB runs these in milliseconds even on large datasets.

-- ── raw tables (created by loader.py) ─────────────────────────────────────

-- ── 1. Monthly revenue summary ─────────────────────────────────────────────
CREATE OR REPLACE VIEW v_monthly_revenue AS
SELECT
    strftime(sale_date, '%Y-%m')           AS month,
    YEAR(sale_date::date)                  AS year,
    MONTH(sale_date::date)                 AS month_num,
    SUM(revenue)                           AS total_revenue,
    SUM(cost)                              AS total_cost,
    SUM(revenue - cost)                    AS gross_profit,
    ROUND(SUM(revenue - cost)
        / NULLIF(SUM(revenue), 0) * 100, 1) AS gross_margin_pct,
    COUNT(DISTINCT sale_id)                AS transaction_count,
    COUNT(DISTINCT customer_id)            AS active_customers
FROM sales
GROUP BY 1, 2, 3
ORDER BY 1;

-- ── 2. Month-over-month growth ─────────────────────────────────────────────
CREATE OR REPLACE VIEW v_mom_growth AS
SELECT
    month,
    total_revenue,
    LAG(total_revenue) OVER (ORDER BY month) AS prev_revenue,
    ROUND(
        (total_revenue - LAG(total_revenue) OVER (ORDER BY month))
        / NULLIF(LAG(total_revenue) OVER (ORDER BY month), 0) * 100,
    1) AS mom_growth_pct,
    -- rolling 4-month average to smooth out noise
    ROUND(AVG(total_revenue) OVER (
        ORDER BY month ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
    ), 1) AS rolling_4m_avg
FROM v_monthly_revenue
ORDER BY month;

-- ── 3. Customer KPIs ───────────────────────────────────────────────────────
CREATE OR REPLACE VIEW v_customer_kpis AS
WITH monthly_active AS (
    SELECT
        strftime(sale_date, '%Y-%m') AS month,
        COUNT(DISTINCT customer_id)  AS active_customers
    FROM sales
    GROUP BY 1
),
churned AS (
    SELECT
        strftime(churn_date, '%Y-%m') AS month,
        COUNT(*)                       AS churned_customers
    FROM customers
    WHERE churn_date IS NOT NULL
    GROUP BY 1
)
SELECT
    m.month,
    m.active_customers,
    COALESCE(c.churned_customers, 0) AS churned_customers,
    ROUND(
        COALESCE(c.churned_customers, 0)::FLOAT
        / NULLIF(m.active_customers, 0) * 100,
    1) AS churn_rate_pct
FROM monthly_active m
LEFT JOIN churned c ON m.month = c.month
ORDER BY m.month;

-- ── 4. Revenue per customer ────────────────────────────────────────────────
CREATE OR REPLACE VIEW v_revenue_per_customer AS
SELECT
    strftime(sale_date, '%Y-%m')            AS month,
    ROUND(SUM(revenue)
        / NULLIF(COUNT(DISTINCT customer_id), 0), 2) AS rev_per_customer,
    ROUND(SUM(revenue)
        / NULLIF(COUNT(DISTINCT sale_id), 0), 2)     AS avg_order_value
FROM sales
GROUP BY 1
ORDER BY 1;

-- ── 5. Product mix ─────────────────────────────────────────────────────────
CREATE OR REPLACE VIEW v_product_mix AS
SELECT
    category,
    SUM(revenue)                                    AS category_revenue,
    COUNT(DISTINCT sale_id)                         AS transactions,
    ROUND(SUM(revenue)
        / SUM(SUM(revenue)) OVER () * 100, 1)       AS revenue_share_pct,
    ROUND(AVG(discount_pct) * 100, 1)               AS avg_discount_pct
FROM sales
GROUP BY category
ORDER BY category_revenue DESC;

-- ── 6. Top customers by revenue ────────────────────────────────────────────
CREATE OR REPLACE VIEW v_top_customers AS
SELECT
    s.customer_id,
    c.name              AS customer_name,
    c.segment,
    c.region,
    SUM(s.revenue)      AS total_revenue,
    COUNT(DISTINCT s.sale_id) AS orders,
    ROUND(SUM(s.revenue)
        / COUNT(DISTINCT s.sale_id), 2) AS avg_order_value
FROM sales s
JOIN customers c ON s.customer_id = c.customer_id
GROUP BY 1, 2, 3, 4
ORDER BY total_revenue DESC
LIMIT 10;

-- ── 7. Segment performance ─────────────────────────────────────────────────
CREATE OR REPLACE VIEW v_segment_performance AS
SELECT
    c.segment,
    SUM(s.revenue)                     AS total_revenue,
    COUNT(DISTINCT s.customer_id)      AS customers,
    ROUND(SUM(s.revenue)
        / COUNT(DISTINCT s.customer_id), 2) AS rev_per_customer,
    ROUND(SUM(s.revenue)
        / SUM(SUM(s.revenue)) OVER () * 100, 1) AS revenue_share_pct
FROM sales s
JOIN customers c ON s.customer_id = c.customer_id
GROUP BY c.segment
ORDER BY total_revenue DESC;
