"""
Generates the weekly Excel report and an email-ready HTML digest.
Excel gets three sheets: KPI summary, monthly breakdown, top customers.
The email digest is a self-contained HTML table you can paste into any email client.
"""

from pathlib import Path
from datetime import date
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import PatternFill, Font, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.formatting.rule import ColorScaleRule

from kpis import get_connection, fetch_all_kpis, headline_kpis

OUT = Path(__file__).parent / "output"
OUT.mkdir(exist_ok=True)

BLUE_DARK = PatternFill("solid", fgColor="1e3a5f")
BLUE_MID  = PatternFill("solid", fgColor="2563EB")
ALT       = PatternFill("solid", fgColor="EFF6FF")
POS       = PatternFill("solid", fgColor="DCFCE7")
NEG       = PatternFill("solid", fgColor="FEE2E2")

HDR_FONT  = Font(bold=True, color="FFFFFF", name="Calibri", size=10)
BOLD      = Font(bold=True, name="Calibri", size=10)
BODY      = Font(name="Calibri", size=10)
THIN      = Border(
    bottom=Side(style="thin", color="E2E8F0"),
    right=Side(style="thin", color="E2E8F0"),
)

def h(ws, r, c, v):
    cell = ws.cell(r, c, v)
    cell.fill = BLUE_DARK; cell.font = HDR_FONT
    cell.alignment = Alignment(horizontal="center")
    cell.border = THIN

def b(ws, r, c, v, fmt=None, alt=False, pn=False):
    cell = ws.cell(r, c, v)
    cell.font = BODY; cell.border = THIN
    if fmt: cell.number_format = fmt
    if alt: cell.fill = ALT
    if pn and isinstance(v, (int, float)):
        cell.fill = POS if v >= 0 else NEG
    return cell

def autofit(ws):
    for col in ws.columns:
        mx = max((len(str(c.value or "")) for c in col), default=8)
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(mx + 4, 28)


def build_excel(kpis, hdl):
    wb = Workbook()

    # ── Sheet 1: KPI Summary ──────────────────────────────────────────
    ws = wb.active
    ws.title = "KPI Summary"
    ws["A1"] = f"Weekly KPI Report — {date.today().isoformat()}"
    ws["A1"].font = Font(bold=True, size=13, color="1e3a5f", name="Calibri")
    ws.merge_cells("A1:D1")

    kpi_rows = [
        ("YTD Revenue ($)",        hdl["ytd_revenue"],      "#,##0.0"),
        ("YTD Gross Profit ($)",   hdl["ytd_gross_profit"], "#,##0.0"),
        ("Avg Gross Margin",       hdl["avg_gross_margin"], '0.0"%"'),
        ("Latest MoM Growth",      hdl["latest_mom_growth"],'0.0"%"'),
        ("Avg Monthly Churn Rate", hdl["avg_churn_rate"],   '0.0"%"'),
        ("Total Transactions",     hdl["total_transactions"],"#,##0"),
        ("Peak Revenue Month",     hdl["peak_revenue_month"],None),
    ]
    for col, header in enumerate(["Metric", "Value", "", ""], 1):
        h(ws, 3, col, header)
    for i, (label, val, fmt) in enumerate(kpi_rows, start=4):
        alt = i % 2 == 0
        b(ws, i, 1, label, alt=alt)
        ws.cell(i, 1).font = BOLD
        b(ws, i, 2, val, fmt=fmt, alt=alt)
    autofit(ws)

    # ── Sheet 2: Monthly Breakdown ────────────────────────────────────
    ws2 = wb.create_sheet("Monthly Breakdown")
    mr = kpis["monthly_revenue"]
    cols = ["month", "total_revenue", "gross_profit",
            "gross_margin_pct", "transaction_count", "active_customers"]
    labels = ["Month", "Revenue ($)", "Gross Profit ($)",
              "Gross Margin %", "Transactions", "Active Customers"]
    for c, lbl in enumerate(labels, 1):
        h(ws2, 1, c, lbl)
    for r_idx, row in mr[cols].iterrows():
        r = r_idx + 2
        alt = r % 2 == 0
        for c_idx, (col, val) in enumerate(zip(cols, row.values), 1):
            fmt = "#,##0.0" if col in ("total_revenue", "gross_profit") else \
                  '0.0"%"' if col == "gross_margin_pct" else None
            b(ws2, r, c_idx, val, fmt=fmt, alt=alt)
    # color scale on gross margin
    ws2.conditional_formatting.add(
        f"D2:D{len(mr)+1}",
        ColorScaleRule(start_type="min", start_color="FEE2E2",
                       mid_type="percentile", mid_value=50, mid_color="FEF9C3",
                       end_type="max", end_color="DCFCE7"),
    )
    autofit(ws2)

    # ── Sheet 3: Top Customers ────────────────────────────────────────
    ws3 = wb.create_sheet("Top Customers")
    tc = kpis["top_customers"]
    for c, col in enumerate(tc.columns, 1):
        h(ws3, 1, c, col.replace("_", " ").title())
    for r_idx, row in tc.iterrows():
        r = r_idx + 2
        alt = r % 2 == 0
        for c_idx, val in enumerate(row.values, 1):
            fmt = "#,##0.00" if isinstance(val, float) else None
            b(ws3, r, c_idx, val, fmt=fmt, alt=alt)
    autofit(ws3)

    path = OUT / f"kpi_report_{date.today().isoformat()}.xlsx"
    wb.save(str(path))
    print(f"  excel  -> {path}")


def build_email_digest(kpis, hdl):
    """Produces an HTML email digest table - paste into any email client."""
    mr = kpis["monthly_revenue"]
    last3 = mr.tail(3)

    rows = "".join(
        f"<tr style='background:{'#eff6ff' if i%2==0 else '#fff'}'>"
        f"<td style='padding:6px 12px;border-bottom:1px solid #e2e8f0'>{r['month']}</td>"
        f"<td style='padding:6px 12px;border-bottom:1px solid #e2e8f0;text-align:right'>${r['total_revenue']:,.0f}</td>"
        f"<td style='padding:6px 12px;border-bottom:1px solid #e2e8f0;text-align:right'>{r['gross_margin_pct']:.1f}%</td>"
        f"</tr>"
        for i, (_, r) in enumerate(last3.iterrows())
    )

    html = f"""
<div style="font-family:Calibri,Arial,sans-serif;max-width:600px;border:1px solid #e2e8f0;border-radius:8px;overflow:hidden">
  <div style="background:#1e3a5f;padding:16px 20px">
    <h2 style="color:#fff;margin:0;font-size:16px">Weekly KPI Digest — {date.today().isoformat()}</h2>
  </div>
  <div style="padding:16px 20px;background:#f8fafc">
    <table style="width:100%;border-collapse:collapse;font-size:13px">
      <tr>
        <td style="padding:8px;background:#fff;border-radius:6px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#2563eb">${hdl['ytd_revenue']:,.0f}</div>
          <div style="color:#64748b;font-size:11px">YTD Revenue</div>
        </td>
        <td style="padding:8px;background:#fff;border-radius:6px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#22c55e">{hdl['avg_gross_margin']:.1f}%</div>
          <div style="color:#64748b;font-size:11px">Avg Gross Margin</div>
        </td>
        <td style="padding:8px;background:#fff;border-radius:6px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:{'#22c55e' if hdl['latest_mom_growth']>=0 else '#ef4444'}">{hdl['latest_mom_growth']:+.1f}%</div>
          <div style="color:#64748b;font-size:11px">Latest MoM Growth</div>
        </td>
        <td style="padding:8px;background:#fff;border-radius:6px;text-align:center">
          <div style="font-size:20px;font-weight:700;color:#f59e0b">{hdl['avg_churn_rate']:.1f}%</div>
          <div style="color:#64748b;font-size:11px">Avg Churn Rate</div>
        </td>
      </tr>
    </table>
  </div>
  <table style="width:100%;border-collapse:collapse;font-size:13px">
    <tr style="background:#1e3a5f;color:#fff">
      <th style="padding:8px 12px;text-align:left">Month</th>
      <th style="padding:8px 12px;text-align:right">Revenue</th>
      <th style="padding:8px 12px;text-align:right">Margin</th>
    </tr>
    {rows}
  </table>
</div>"""

    path = OUT / f"email_digest_{date.today().isoformat()}.html"
    path.write_text(html)
    print(f"  email  -> {path}")


def build_reports():
    con  = get_connection()
    kpis = fetch_all_kpis(con)
    hdl  = headline_kpis(kpis)
    build_excel(kpis, hdl)
    build_email_digest(kpis, hdl)


if __name__ == "__main__":
    build_reports()
