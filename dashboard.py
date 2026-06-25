"""
Builds the interactive HTML dashboard. Dark theme, self-contained file,
opens in any browser. Designed to be dropped in a shared drive or emailed.
"""

import plotly.graph_objects as go
import plotly.subplots as sp
from pathlib import Path

from kpis import get_connection, fetch_all_kpis, headline_kpis

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

BLUE   = "#3b82f6"
GREEN  = "#22c55e"
RED    = "#ef4444"
AMBER  = "#f59e0b"
PURPLE = "#8b5cf6"
GRAY   = "#64748b"
TEAL   = "#14b8a6"


def build_dashboard():
    con  = get_connection()
    kpis = fetch_all_kpis(con)
    hdl  = headline_kpis(kpis)

    mr  = kpis["monthly_revenue"]
    mom = kpis["mom_growth"]
    ck  = kpis["customer_kpis"]
    rpc = kpis["revenue_per_cust"]
    pm  = kpis["product_mix"]
    tc  = kpis["top_customers"]
    sp_ = kpis["segment_performance"]

    fig = sp.make_subplots(
        rows=3, cols=2,
        subplot_titles=(
            "Monthly Revenue & Gross Profit",
            "MoM Growth % with 4-Month Rolling Average",
            "Customer Churn Rate (Monthly)",
            "Revenue per Customer & Avg Order Value",
            "Revenue Mix by Product Category",
            "Revenue by Customer Segment",
        ),
        vertical_spacing=0.13,
        horizontal_spacing=0.08,
        specs=[
            [{"type": "bar"}, {"type": "scatter"}],
            [{"type": "scatter"}, {"type": "scatter"}],
            [{"type": "pie"}, {"type": "bar"}],
        ],
    )

    # ── 1. Revenue + Gross Profit bars ────────────────────────────────
    fig.add_trace(go.Bar(
        x=mr["month"], y=mr["total_revenue"],
        name="Revenue", marker_color=BLUE, opacity=0.85,
    ), row=1, col=1)
    fig.add_trace(go.Bar(
        x=mr["month"], y=mr["gross_profit"],
        name="Gross Profit", marker_color=TEAL, opacity=0.85,
    ), row=1, col=1)

    # ── 2. MoM growth + rolling avg ───────────────────────────────────
    colors_mom = [GREEN if v >= 0 else RED
                  for v in mom["mom_growth_pct"].fillna(0)]
    fig.add_trace(go.Bar(
        x=mom["month"], y=mom["mom_growth_pct"],
        name="MoM Growth %", marker_color=colors_mom, showlegend=False,
    ), row=1, col=2)
    fig.add_trace(go.Scatter(
        x=mom["month"], y=mom["rolling_4m_avg"],
        name="Rolling 4M Avg", line=dict(color=AMBER, width=2, dash="dot"),
        showlegend=True,
    ), row=1, col=2)
    fig.add_hline(y=0, line_color=GRAY, line_dash="dash", row=1, col=2)

    # ── 3. Churn rate ─────────────────────────────────────────────────
    fig.add_trace(go.Scatter(
        x=ck["month"], y=ck["churn_rate_pct"],
        fill="tozeroy", fillcolor="rgba(239,68,68,0.12)",
        line=dict(color=RED, width=2),
        name="Churn Rate %", showlegend=False,
    ), row=2, col=1)

    # ── 4. Rev per customer + AOV ─────────────────────────────────────
    fig.add_trace(go.Scatter(
        x=rpc["month"], y=rpc["rev_per_customer"],
        line=dict(color=PURPLE, width=2),
        name="Rev / Customer", showlegend=False,
    ), row=2, col=2)
    fig.add_trace(go.Scatter(
        x=rpc["month"], y=rpc["avg_order_value"],
        line=dict(color=AMBER, width=2, dash="dot"),
        name="Avg Order Value", showlegend=False,
    ), row=2, col=2)

    # ── 5. Product mix pie ────────────────────────────────────────────
    fig.add_trace(go.Pie(
        labels=pm["category"],
        values=pm["category_revenue"].round(0),
        hole=0.45,
        marker_colors=[BLUE, TEAL, PURPLE, AMBER, RED],
        showlegend=True,
    ), row=3, col=1)

    # ── 6. Segment bars ───────────────────────────────────────────────
    fig.add_trace(go.Bar(
        x=sp_["segment"], y=sp_["total_revenue"],
        marker_color=[BLUE, TEAL, PURPLE],
        showlegend=False,
    ), row=3, col=2)

    # headline KPI banner
    kpi_text = (
        f"YTD Revenue: ${hdl['ytd_revenue']:,.0f}  |  "
        f"Gross Profit: ${hdl['ytd_gross_profit']:,.0f}  |  "
        f"Avg Margin: {hdl['avg_gross_margin']:.1f}%  |  "
        f"Latest MoM Growth: {hdl['latest_mom_growth']:+.1f}%  |  "
        f"Avg Churn: {hdl['avg_churn_rate']:.1f}%  |  "
        f"Peak Month: {hdl['peak_revenue_month']}"
    )

    fig.update_layout(
        title=dict(
            text=f"KPI Dashboard — 2024 Full Year<br>"
                 f"<sup style='color:#94a3b8'>{kpi_text}</sup>",
            font=dict(size=18, color="#f8fafc"),
        ),
        height=1100,
        barmode="group",
        template="plotly_dark",
        paper_bgcolor="#0f172a",
        plot_bgcolor="#1e293b",
        font=dict(family="Inter, Segoe UI, Arial", color="#e2e8f0", size=12),
        legend=dict(orientation="h", y=-0.02, font=dict(size=11)),
        margin=dict(t=130, b=60, l=60, r=60),
    )

    out = OUT / "kpi_dashboard.html"
    fig.write_html(str(out), include_plotlyjs="cdn")
    print(f"  dashboard -> {out}")
    return hdl


if __name__ == "__main__":
    build_dashboard()
