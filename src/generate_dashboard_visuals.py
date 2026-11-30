"""
Executive 16:9 Dashboard Renderer (Phase 7)
-------------------------------------------
Renders all 5 Power BI dashboard pages directly from SQL analytical outputs
using the exact NovaCart BI color palette:
  Dark Navy: #14213D | Blue: #2878B5 | Teal: #16A6A1
  Light BG:  #F5F7FA | Card: #FFFFFF | Neutral: #697586
"""

from __future__ import annotations

from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import seaborn as sns

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_OUT = PROJECT_ROOT / "data" / "processed" / "sql_outputs"
SHOTS_DIR = PROJECT_ROOT / "powerbi" / "dashboard_screenshots"

NAVY = "#14213D"
BLUE = "#2878B5"
TEAL = "#16A6A1"
BG = "#F5F7FA"
CARD = "#FFFFFF"
GREY = "#697586"
CORAL = "#E07A5F"
BORDER = "#DCE3EC"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = BORDER
plt.rcParams["axes.linewidth"] = 0.8


def style_ax(ax, title: str, subtitle: str = "") -> None:
    ax.set_facecolor(CARD)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(BORDER)
    ax.spines["bottom"].set_color(BORDER)
    ax.tick_params(colors="#334155", labelsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35, color="#CBD5E1")
    ax.set_axisbelow(True)
    if subtitle:
        ax.set_title(f"{title}\n{subtitle}", loc="left", fontsize=10.5, fontweight="bold", color=NAVY, pad=10)
    else:
        ax.set_title(title, loc="left", fontsize=11, fontweight="bold", color=NAVY, pad=10)


def draw_header_and_kpis(fig, page_title: str, page_sub: str, kpis: list[tuple[str, str, str]]) -> None:
    # Top navy banner
    banner = patches.Rectangle((0.0, 0.915), 1.0, 0.085, transform=fig.transFigure, facecolor=NAVY, zorder=0)
    fig.patches.append(banner)
    fig.text(0.025, 0.962, f"NOVACART RETAIL  |  {page_title}", fontsize=15, fontweight="bold", color="#FFFFFF")
    fig.text(0.025, 0.930, page_sub, fontsize=9.5, color="#CBD5E1")
    fig.text(0.975, 0.946, "2024-01-01 to 2025-12-31  |  Completed Qualifying Orders", ha="right", fontsize=9, color="#93C5FD")

    # KPI card strip
    n = len(kpis)
    left_margin = 0.025
    gap = 0.012
    total_w = 0.95 - gap * (n - 1)
    card_w = total_w / n
    y0, h = 0.795, 0.10

    for i, (label, val, sub) in enumerate(kpis):
        x0 = left_margin + i * (card_w + gap)
        rect = patches.FancyBboxPatch(
            (x0, y0), card_w, h,
            boxstyle="round,pad=0.004,rounding_size=0.01",
            transform=fig.transFigure, facecolor=CARD, edgecolor=BORDER, linewidth=1.2, zorder=2,
        )
        accent = patches.Rectangle((x0, y0), 0.004, h, transform=fig.transFigure, facecolor=TEAL if i % 2 == 0 else BLUE, zorder=3)
        fig.patches.extend([rect, accent])
        fig.text(x0 + 0.012, y0 + 0.068, label.upper(), fontsize=8.0, fontweight="bold", color=GREY, parse_math=False)
        fig.text(x0 + 0.012, y0 + 0.031, val, fontsize=14.0, fontweight="bold", color=NAVY, parse_math=False)
        fig.text(x0 + 0.012, y0 + 0.008, sub, fontsize=7.8, color=TEAL if "+" in sub or "YoY" in sub else GREY, parse_math=False)


def page_1_executive_overview() -> None:
    a1 = pd.read_csv(SQL_OUT / "a1_overall_business_kpis.csv").iloc[0]
    a2 = pd.read_csv(SQL_OUT / "a2_monthly_performance_and_growth.csv")
    a4 = pd.read_csv(SQL_OUT / "a4_annual_yoy_summary.csv")
    d1 = pd.read_csv(SQL_OUT / "d1_repeat_purchase_overview.csv").iloc[0]
    d4 = pd.read_csv(SQL_OUT / "d4_monthly_new_vs_returning_revenue.csv")
    f1 = pd.read_csv(SQL_OUT / "f1_category_performance_scorecard.csv")
    f3 = pd.read_csv(SQL_OUT / "f3_top_10_products_by_revenue.csv")

    yoy_rev_pct = a4.iloc[1]["yoy_revenue_growth_pct"]

    fig = plt.figure(figsize=(16, 9), dpi=160, facecolor=BG)
    kpis = [
        ("Total Net Revenue", f"${a1['total_net_revenue']/1e6:.2f}M", f"+{yoy_rev_pct:.2f}% YoY (2025 vs 2024)"),
        ("Qualifying Orders", f"{int(a1['total_qualifying_orders']):,}", f"{a1['avg_items_per_order']:.2f} avg items/order"),
        ("Active Customers", f"{int(a1['total_active_customers']):,}", "Unique buyers (2024-2025)"),
        ("Average Order Value", f"${a1['average_order_value']:,.2f}", "Net revenue / order"),
        ("Repeat Purchase Rate", f"{d1['repeat_purchase_rate_pct']:.2f}%", f"{int(d1['repeat_customers']):,} repeat buyers"),
        ("Avg Historical CLV", f"${a1['revenue_per_customer']:,.2f}", "24-month net revenue/cust"),
    ]
    draw_header_and_kpis(fig, "PAGE 1: EXECUTIVE OVERVIEW", "Topline Revenue, Order Volume, Category Mix & New vs. Returning Performance", kpis)

    gs = fig.add_gridspec(2, 3, left=0.11, right=0.96, top=0.745, bottom=0.075, hspace=0.40, wspace=0.46)

    # 1. Monthly Revenue Trend
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "Monthly Net Revenue Trend ($)")
    x = np.arange(len(a2))
    ax1.plot(x, a2["net_revenue"] / 1e6, color=NAVY, lw=2.3, marker="o", markersize=3.5)
    ax1.fill_between(x, a2["net_revenue"] / 1e6, color=BLUE, alpha=0.14)
    ax1.set_xticks(x[::4])
    ax1.set_xticklabels(a2["order_month"].iloc[::4], rotation=25, ha="right", fontsize=7.5)
    ax1.yaxis.set_major_formatter(mticker.FormatStrFormatter("$%.2fM"))

    # 2. Monthly Qualifying Orders
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "Monthly Qualifying Orders")
    ax2.bar(x, a2["total_orders"], color=[TEAL if m.endswith(("11", "12")) else BLUE for m in a2["order_month"]], width=0.72)
    ax2.set_xticks(x[::4])
    ax2.set_xticklabels(a2["order_month"].iloc[::4], rotation=25, ha="right", fontsize=7.5)
    ax2.yaxis.set_major_formatter(mticker.StrMethodFormatter("{x:,.0f}"))

    # 3. Revenue Contribution by Category (Donut)
    ax3 = fig.add_subplot(gs[0, 2])
    ax3.set_facecolor(CARD)
    colors_donut = [NAVY, BLUE, TEAL, "#3D5A80", "#E07A5F", "#94A3B8"]
    ax3.pie(
        f1["net_revenue"],
        labels=None,
        autopct=lambda p: f"{p:.1f}%" if p >= 5 else "",
        pctdistance=0.76,
        colors=colors_donut,
        wedgeprops=dict(width=0.42, edgecolor=CARD, linewidth=2),
        startangle=140,
        textprops=dict(color="#FFFFFF", fontsize=7.8, fontweight="bold"),
    )
    short_cats = [c.replace("Beauty & Personal Care", "Beauty & Care").replace("Apparel & Footwear", "Apparel").replace("Sports & Outdoors", "Sports") for c in f1["category"]]
    ax3.legend(short_cats, loc="upper center", bbox_to_anchor=(0.5, -0.01), ncol=2, frameon=False, fontsize=7.5)
    ax3.set_title("Revenue Share by Category", loc="left", fontsize=11, fontweight="bold", color=NAVY, pad=6)

    # 4. Revenue by Category (Horizontal Bar)
    ax4 = fig.add_subplot(gs[1, 0])
    style_ax(ax4, "Net Revenue by Category ($M)")
    f1_sorted = f1.sort_values("net_revenue", ascending=True)
    ax4.barh(f1_sorted["category"], f1_sorted["net_revenue"] / 1e6, color=BLUE, height=0.6)
    ax4.grid(axis="x", linestyle="--", alpha=0.35, color="#CBD5E1")
    ax4.grid(axis="y", visible=False)
    ax4.tick_params(axis="y", labelsize=8.0)
    for idx, val in enumerate(f1_sorted["net_revenue"]):
        ax4.text(val / 1e6 + 0.12, idx, f"${val/1e6:.2f}M", va="center", fontsize=8, color=NAVY, fontweight="bold")
    ax4.set_xlim(0, f1_sorted["net_revenue"].max() / 1e6 * 1.25)
    ax4.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.1fM"))

    # 5. New vs Returning Customer Revenue
    ax5 = fig.add_subplot(gs[1, 1])
    style_ax(ax5, "New vs. Returning Revenue")
    ax5.bar(x, d4["returning_customer_revenue"] / 1e6, label="Returning", color=TEAL, width=0.72)
    ax5.bar(x, d4["new_customer_revenue"] / 1e6, bottom=d4["returning_customer_revenue"] / 1e6, label="New", color=NAVY, width=0.72)
    ax5.set_xticks(x[::4])
    ax5.set_xticklabels(d4["order_month"].iloc[::4], rotation=25, ha="right", fontsize=7.5)
    ax5.yaxis.set_major_formatter(mticker.FormatStrFormatter("$%.2fM"))
    ax5.legend(frameon=False, fontsize=7.8, loc="upper left")

    # 6. Top 10 Products by Revenue
    ax6 = fig.add_subplot(gs[1, 2])
    style_ax(ax6, "Top 10 Products by Net Revenue")
    f3_s = f3.sort_values("net_revenue", ascending=True)
    short_names = [n[:19] + ".." if len(n) > 19 else n for n in f3_s["product_name"]]
    ax6.barh(short_names, f3_s["net_revenue"] / 1e3, color=NAVY, height=0.64)
    ax6.grid(axis="x", linestyle="--", alpha=0.35, color="#CBD5E1")
    ax6.grid(axis="y", visible=False)
    ax6.tick_params(axis="y", labelsize=7.3)
    ax6.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.0fK"))

    fig.savefig(SHOTS_DIR / "page_1_executive_overview.png", dpi=160, facecolor=BG)
    plt.close(fig)


def page_2_customer_intelligence() -> None:
    a1 = pd.read_csv(SQL_OUT / "a1_overall_business_kpis.csv").iloc[0]
    b1 = pd.read_csv(SQL_OUT / "b1_customer_order_distribution.csv")
    b2 = pd.read_csv(SQL_OUT / "b2_top_customers_by_spend_and_frequency.csv").head(10)
    c1 = pd.read_csv(SQL_OUT / "c1_clv_distribution_and_top_bottom_deciles.csv").iloc[0]
    c2 = pd.read_csv(SQL_OUT / "c2_clv_by_customer_segment.csv")
    c4 = pd.read_csv(SQL_OUT / "c4_clv_decile_pareto.csv").sort_values("clv_decile")
    d1 = pd.read_csv(SQL_OUT / "d1_repeat_purchase_overview.csv").iloc[0]

    fig = plt.figure(figsize=(16, 9), dpi=160, facecolor=BG)
    kpis = [
        ("Unique Customers", f"{int(c1['total_customers']):,}", "With >= 1 completed order"),
        ("Mean / Median CLV", f"${c1['mean_clv']:,.0f} / ${c1['median_clv']:,.0f}", "Historical 24-mo net CLV"),
        ("Top 10% CLV Share", f"{c1['top_10_pct_revenue_share_pct']:.1f}%", f"${c1['top_10_pct_revenue']/1e6:.2f}M revenue"),
        ("Repeat Purchase Rate", f"{d1['repeat_purchase_rate_pct']:.2f}%", f"{d1['repeat_revenue_share_pct']:.1f}% of net revenue"),
        ("Orders / Customer", f"{d1['orders_per_customer']:.2f}", f"Avg gap: {d1['avg_days_between_purchases']:.1f} days"),
    ]
    draw_header_and_kpis(fig, "PAGE 2: CUSTOMER INTELLIGENCE", "Customer Lifetime Value Concentration, Order Frequency & Account Segment Economics", kpis)

    gs = fig.add_gridspec(2, 3, left=0.06, right=0.975, top=0.745, bottom=0.075, hspace=0.40, wspace=0.36)

    # 1. Segment Revenue & Customer Share
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "Customer vs. Revenue Share by Segment")
    idx = np.arange(len(c2))
    w = 0.35
    ax1.bar(idx - w/2, c2["customer_share_pct"], width=w, label="% Customers", color=BLUE)
    ax1.bar(idx + w/2, c2["revenue_share_pct"], width=w, label="% Revenue", color=NAVY)
    ax1.set_xticks(idx)
    ax1.set_xticklabels(c2["customer_segment"])
    ax1.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f%%"))
    ax1.legend(frameon=False, fontsize=8)

    # 2. Average CLV & AOV by Account Segment
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "Average Historical CLV by Segment ($)")
    c2_s = c2.sort_values("avg_clv", ascending=True)
    ax2.barh(c2_s["customer_segment"], c2_s["avg_clv"], color=[GREY, TEAL, NAVY], height=0.52)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    ax2.grid(axis="y", visible=False)
    for i, v in enumerate(c2_s["avg_clv"]):
        ax2.text(v + 40, i, f"${v:,.0f}", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    ax2.set_xlim(0, c2_s["avg_clv"].max() * 1.22)

    # 3. First-Time vs Repeat Customer Revenue Split
    ax3 = fig.add_subplot(gs[0, 2])
    style_ax(ax3, "First-Time vs. Repeat Customer Split")
    cats = ["% of Customers", "% of Net Revenue"]
    repeat_vals = [d1["repeat_purchase_rate_pct"], d1["repeat_revenue_share_pct"]]
    one_vals = [100 - repeat_vals[0], 100 - repeat_vals[1]]
    ax3.bar(cats, repeat_vals, label="Repeat (2+ orders)", color=TEAL, width=0.5)
    ax3.bar(cats, one_vals, bottom=repeat_vals, label="One-Time (1 order)", color=CORAL, width=0.5)
    for i, (rv, ov) in enumerate(zip(repeat_vals, one_vals)):
        ax3.text(i, rv / 2, f"{rv:.1f}%", ha="center", va="center", color="#FFFFFF", fontweight="bold", fontsize=9)
        ax3.text(i, rv + ov / 2, f"{ov:.1f}%", ha="center", va="center", color="#FFFFFF", fontweight="bold", fontsize=9)
    ax3.legend(frameon=False, fontsize=8, loc="upper right")
    ax3.set_ylim(0, 112)

    # 4. Order Frequency Bucket Distribution
    ax4 = fig.add_subplot(gs[1, 0])
    style_ax(ax4, "Customer Distribution by Order Count")
    ax4.bar(b1["order_frequency_bucket"], b1["pct_of_customers"], color=BLUE, width=0.55)
    ax4.plot(range(len(b1)), b1["pct_of_revenue"], color=NAVY, marker="o", lw=2, label="% of Revenue")
    ax4.tick_params(axis="x", rotation=18, labelsize=7.5)
    ax4.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f%%"))
    ax4.legend(frameon=False, fontsize=8)

    # 5. CLV Deciles (Pareto Concentration)
    ax5 = fig.add_subplot(gs[1, 1])
    style_ax(ax5, "Revenue Share by Customer CLV Decile (1=Lowest, 10=Top)")
    colors_dec = [TEAL if d >= 9 else BLUE for d in c4["clv_decile"]]
    ax5.bar(c4["clv_decile"].astype(str), c4["revenue_share_pct"], color=colors_dec, width=0.65)
    ax5.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f%%"))
    ax5.set_xlabel("CLV Decile", fontsize=8.5, color=GREY)

    # 6. Top 10 Customers by CLV
    ax6 = fig.add_subplot(gs[1, 2])
    style_ax(ax6, "Top 10 Customers by Historical CLV ($)")
    b2_s = b2.sort_values("historical_clv", ascending=True)
    labels_t10 = [f"{r.customer_name} ({r.customer_segment[:4]})" for r in b2_s.itertuples()]
    ax6.barh(labels_t10, b2_s["historical_clv"] / 1e3, color=NAVY, height=0.64)
    ax6.grid(axis="x", linestyle="--", alpha=0.35)
    ax6.grid(axis="y", visible=False)
    ax6.tick_params(axis="y", labelsize=7.5)
    ax6.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.1fK"))

    fig.savefig(SHOTS_DIR / "page_2_customer_intelligence.png", dpi=160, facecolor=BG)
    plt.close(fig)


def page_3_retention_cohorts() -> None:
    e1 = pd.read_csv(SQL_OUT / "e1_monthly_cohort_retention_matrix.csv")
    e2 = pd.read_csv(SQL_OUT / "e2_cohort_retention_summary_curve.csv")
    e3 = pd.read_csv(SQL_OUT / "e3_retention_by_acquisition_category.csv")
    b4 = pd.read_csv(SQL_OUT / "b4_purchase_interval_by_segment.csv")
    d1 = pd.read_csv(SQL_OUT / "d1_repeat_purchase_overview.csv").iloc[0]
    d4 = pd.read_csv(SQL_OUT / "d4_monthly_new_vs_returning_revenue.csv")

    fig = plt.figure(figsize=(16, 9), dpi=160, facecolor=BG)
    m1_val = float(e2.loc[e2["month_number"] == 1, "weighted_retention_rate_pct"].iloc[0])
    m3_val = float(e2.loc[e2["month_number"] == 3, "weighted_retention_rate_pct"].iloc[0])
    m6_val = float(e2.loc[e2["month_number"] == 6, "weighted_retention_rate_pct"].iloc[0])
    kpis = [
        ("Month 1 Retention", f"{m1_val:.2f}%", "Weighted across 23 eligible cohorts"),
        ("Month 3 Retention", f"{m3_val:.2f}%", "Weighted across 21 eligible cohorts"),
        ("Month 6 Retention", f"{m6_val:.2f}%", "Weighted across 18 eligible cohorts"),
        ("Avg Days Between Orders", f"{d1['avg_days_between_purchases']:.1f}d", "Across repeat purchase pairs"),
        ("Returning Rev Share", f"{d1['repeat_revenue_share_pct']:.1f}%", f"${d1['repeat_customer_revenue']/1e6:.2f}M from repeaters"),
    ]
    draw_header_and_kpis(fig, "PAGE 3: RETENTION & COHORT ANALYSIS", "Monthly Cohort Decay Matrix, Category Acquisition Retention & Inter-Purchase Cadence", kpis)

    gs = fig.add_gridspec(2, 2, left=0.055, right=0.975, top=0.745, bottom=0.07, hspace=0.36, wspace=0.22, width_ratios=[1.35, 1.0])

    # 1. Cohort Heatmap (Top-left spanning visually well — let's show 2024 cohorts M0..M12 for clean legibility)
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "Monthly Cohort Retention Heatmap (2024 Cohorts, M0–M12)")
    piv = e1[(e1["cohort_month"] <= "2024-12") & (e1["month_number"] <= 12)].pivot(
        index="cohort_month", columns="month_number", values="retention_rate_pct"
    )
    sns.heatmap(
        piv, annot=True, fmt=".0f", cmap="YlGnBu", cbar=False,
        linewidths=0.4, linecolor="#F1F5F9", ax=ax1, annot_kws={"size": 7},
        vmin=0, vmax=35,
    )
    ax1.set_xlabel("Months Since First Purchase", fontsize=8.5, color=GREY)
    ax1.set_ylabel("Cohort Month", fontsize=8.5, color=GREY)
    ax1.tick_params(labelsize=7.5)

    # 2. Weighted Retention Curve M1..M12
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "Weighted Retention Curve (M1–M12, Uncensored Cohorts)")
    e2_sub = e2[e2["month_number"] >= 1]
    ax2.plot(e2_sub["month_number"], e2_sub["weighted_retention_rate_pct"], marker="o", color=TEAL, lw=2.5)
    ax2.fill_between(e2_sub["month_number"], e2_sub["weighted_retention_rate_pct"], color=TEAL, alpha=0.14)
    for r in e2_sub.itertuples():
        if r.month_number in (1, 2, 4, 6, 8, 12):
            ax2.text(r.month_number, r.weighted_retention_rate_pct + 0.7, f"{r.weighted_retention_rate_pct:.1f}%", ha="center", fontsize=7.5, fontweight="bold", color=NAVY)
    ax2.set_ylim(0, 28)
    ax2.set_xticks(range(1, 13))
    ax2.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f%%"))
    ax2.set_xlabel("Months Elapsed", fontsize=8.5, color=GREY)

    # 3. Monthly Returning Revenue Share %
    ax3 = fig.add_subplot(gs[1, 0])
    style_ax(ax3, "Returning Customer Revenue Share % Over Time")
    x = np.arange(len(d4))
    ax3.plot(x, d4["returning_revenue_share_pct"], color=NAVY, lw=2.3, marker="s", markersize=3.5)
    ax3.fill_between(x, d4["returning_revenue_share_pct"], color=BLUE, alpha=0.14)
    ax3.set_xticks(x[::3])
    ax3.set_xticklabels(d4["order_month"].iloc[::3], rotation=25, ha="right", fontsize=7.5)
    ax3.yaxis.set_major_formatter(mticker.FormatStrFormatter("%.0f%%"))

    # 4. Retention by First Acquisition Category
    ax4 = fig.add_subplot(gs[1, 1])
    style_ax(ax4, "Overall Repeat Rate by First-Purchased Category (%)")
    e3_s = e3.sort_values("any_subsequent_month_retention_pct", ascending=True)
    colors_e3 = [CORAL if v < 72 else TEAL for v in e3_s["any_subsequent_month_retention_pct"]]
    ax4.barh(e3_s["acquisition_category"], e3_s["any_subsequent_month_retention_pct"], color=colors_e3, height=0.58)
    ax4.grid(axis="x", linestyle="--", alpha=0.35)
    ax4.grid(axis="y", visible=False)
    for i, v in enumerate(e3_s["any_subsequent_month_retention_pct"]):
        ax4.text(v + 1.0, i, f"{v:.1f}%", va="center", fontsize=8, fontweight="bold", color=NAVY)
    ax4.set_xlim(0, 108)

    fig.savefig(SHOTS_DIR / "page_3_retention_cohorts.png", dpi=160, facecolor=BG)
    plt.close(fig)


def page_4_product_category() -> None:
    f1 = pd.read_csv(SQL_OUT / "f1_category_performance_scorecard.csv")
    f2 = pd.read_csv(SQL_OUT / "f2_subcategory_performance.csv").head(10)
    f3 = pd.read_csv(SQL_OUT / "f3_top_10_products_by_revenue.csv")
    f4 = pd.read_csv(SQL_OUT / "f4_top_10_products_by_quantity.csv")
    d3 = pd.read_csv(SQL_OUT / "d3_repeat_purchase_rate_by_category.csv")
    i1 = pd.read_csv(SQL_OUT / "i1_returns_and_cancellations_overview.csv").iloc[0]

    fig = plt.figure(figsize=(16, 9), dpi=160, facecolor=BG)
    top_cat = f1.iloc[0]
    kpis = [
        ("Top Revenue Category", top_cat["category"], f"${top_cat['net_revenue']/1e6:.2f}M ({top_cat['revenue_share_pct']:.1f}%)"),
        ("Active SKUs", "180", "6 categories | 18 subcategories"),
        ("Net Units Sold", f"{int(i1['delivered_units'] - i1['returned_units']):,}", f"{int(i1['returned_units']):,} units returned"),
        ("Unit Return Rate", f"{i1['unit_return_rate_pct']:.2f}%", f"${i1['return_revenue_lost']/1e3:,.1f}K return loss"),
        ("Cancellation Rate", f"{i1['cancellation_rate_pct']:.2f}%", f"{int(i1['cancelled_orders']):,} cancelled orders"),
    ]
    draw_header_and_kpis(fig, "PAGE 4: PRODUCT & CATEGORY PERFORMANCE", "Merchandise Revenue Mix, Repeat-Purchase Pull, Top SKUs & Return Leakage", kpis)

    gs = fig.add_gridspec(2, 3, left=0.11, right=0.97, top=0.745, bottom=0.07, hspace=0.40, wspace=0.52)

    # 1. Category Revenue vs Return Rate
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "Category Revenue ($M) & Return %")
    f1_s = f1.sort_values("net_revenue", ascending=True)
    ax1.barh(f1_s["category"], f1_s["net_revenue"] / 1e6, color=BLUE, height=0.58)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.grid(axis="y", visible=False)
    ax1.tick_params(axis="y", labelsize=7.8)
    for i, r in enumerate(f1_s.itertuples()):
        ax1.text(r.net_revenue / 1e6 + 0.12, i, f"${r.net_revenue/1e6:.2f}M ({r.unit_return_rate_pct:.1f}%)", va="center", fontsize=7.3, color=NAVY, fontweight="bold")
    ax1.set_xlim(0, f1_s["net_revenue"].max() / 1e6 * 1.48)

    # 2. Top 10 Subcategories by Revenue
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "Top 10 Subcategories ($M)")
    f2_s = f2.sort_values("net_revenue", ascending=True)
    short_sub = [s[:20] + ".." if len(s) > 20 else s for s in f2_s["subcategory"]]
    ax2.barh(short_sub, f2_s["net_revenue"] / 1e6, color=TEAL, height=0.62)
    ax2.grid(axis="x", linestyle="--", alpha=0.35)
    ax2.grid(axis="y", visible=False)
    ax2.tick_params(axis="y", labelsize=7.5)
    ax2.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.1fM"))

    # 3. Category Repeat Rate vs AOV Bubble Matrix
    ax3 = fig.add_subplot(gs[0, 2])
    style_ax(ax3, "Category AOV vs. Repeat Rate")
    merged_cat = f1.merge(d3[["category", "within_category_repeat_rate_pct"]], on="category")
    ax3.scatter(
        merged_cat["category_aov"],
        merged_cat["within_category_repeat_rate_pct"],
        s=merged_cat["net_revenue"] / 18000,
        color=NAVY, alpha=0.75, edgecolors=TEAL, linewidth=1.8,
    )
    for r in merged_cat.itertuples():
        short_lbl = r.category.split(" & ")[0]
        if r.category_aov > 400:
            ax3.text(r.category_aov - 18, r.within_category_repeat_rate_pct + 2.2, short_lbl, ha="right", fontsize=7.5, fontweight="bold", color=NAVY)
        else:
            ax3.text(r.category_aov + 10, r.within_category_repeat_rate_pct + 0.8, short_lbl, fontsize=7.5, fontweight="bold", color=NAVY)
    ax3.set_xlim(0, 560)
    ax3.set_ylim(28, 60)
    ax3.set_xlabel("Category AOV ($)", fontsize=8.5, color=GREY)
    ax3.set_ylabel("Within-Cat Repeat Rate (%)", fontsize=8.5, color=GREY)

    # 4. Top 10 Products by Revenue
    ax4 = fig.add_subplot(gs[1, 0])
    style_ax(ax4, "Top 10 SKUs by Net Revenue ($K)")
    f3_s = f3.sort_values("net_revenue", ascending=True)
    ax4.barh([n[:19] + ".." if len(n) > 19 else n for n in f3_s["product_name"]], f3_s["net_revenue"] / 1e3, color=NAVY, height=0.62)
    ax4.grid(axis="x", linestyle="--", alpha=0.35)
    ax4.grid(axis="y", visible=False)
    ax4.tick_params(axis="y", labelsize=7.3)
    ax4.xaxis.set_major_formatter(mticker.FormatStrFormatter("$%.0fK"))

    # 5. Top 10 Products by Net Units Sold
    ax5 = fig.add_subplot(gs[1, 1])
    style_ax(ax5, "Top 10 SKUs by Net Units Sold")
    f4_s = f4.sort_values("net_units_sold", ascending=True)
    ax5.barh([n[:19] + ".." if len(n) > 19 else n for n in f4_s["product_name"]], f4_s["net_units_sold"], color=BLUE, height=0.62)
    ax5.grid(axis="x", linestyle="--", alpha=0.35)
    ax5.grid(axis="y", visible=False)
    ax5.tick_params(axis="y", labelsize=7.3)

    # 6. Return Rate % by Category
    ax6 = fig.add_subplot(gs[1, 2])
    style_ax(ax6, "Unit Return Rate % by Category")
    f1_ret = f1.sort_values("unit_return_rate_pct", ascending=True)
    ax6.barh(f1_ret["category"], f1_ret["unit_return_rate_pct"], color=[CORAL if v > 5 else TEAL for v in f1_ret["unit_return_rate_pct"]], height=0.58)
    ax6.grid(axis="x", linestyle="--", alpha=0.35)
    ax6.grid(axis="y", visible=False)
    ax6.tick_params(axis="y", labelsize=7.8)
    for i, v in enumerate(f1_ret["unit_return_rate_pct"]):
        ax6.text(v + 0.18, i, f"{v:.2f}%", va="center", fontsize=8, fontweight="bold", color=NAVY)
    ax6.set_xlim(0, f1_ret["unit_return_rate_pct"].max() * 1.25)

    fig.savefig(SHOTS_DIR / "page_4_product_category.png", dpi=160, facecolor=BG)
    plt.close(fig)


def page_5_rfm_segmentation() -> None:
    g1 = pd.read_csv(SQL_OUT / "g1_rfm_segment_summary.csv")
    g2 = pd.read_csv(SQL_OUT / "g2_rfm_customer_assignments.csv")

    fig = plt.figure(figsize=(16, 9), dpi=160, facecolor=BG)
    champ = g1[g1["rfm_segment"] == "Champions"].iloc[0]
    at_risk = g1[g1["rfm_segment"] == "At Risk"].iloc[0]
    loyal = g1[g1["rfm_segment"] == "Loyal Customers"].iloc[0]
    kpis = [
        ("Champions", f"{int(champ['customer_count']):,} ({champ['customer_share_pct']:.1f}%)", f"${champ['total_net_revenue']/1e6:.2f}M ({champ['revenue_share_pct']:.1f}% rev)"),
        ("Loyal Customers", f"{int(loyal['customer_count']):,} ({loyal['customer_share_pct']:.1f}%)", f"${loyal['total_net_revenue']/1e6:.2f}M ({loyal['revenue_share_pct']:.1f}% rev)"),
        ("At Risk High-Value", f"{int(at_risk['customer_count']):,} ({at_risk['customer_share_pct']:.1f}%)", f"${at_risk['total_net_revenue']/1e6:.2f}M at churn risk!"),
        ("At Risk Avg CLV", f"${at_risk['avg_monetary_clv']:,.0f}", f"Avg {at_risk['avg_recency_days']:.0f}d since last order"),
        ("Champions Avg CLV", f"${champ['avg_monetary_clv']:,.0f}", f"Avg {champ['avg_frequency_orders']:.1f} orders"),
    ]
    draw_header_and_kpis(fig, "PAGE 5: CUSTOMER SEGMENTATION & RFM", "Behavioral Quintile Segmentation, Churn Risk Exposure & Targeted Action Playbook", kpis)

    gs = fig.add_gridspec(2, 2, left=0.10, right=0.94, top=0.745, bottom=0.075, hspace=0.40, wspace=0.26)

    # 1. Revenue by RFM Segment
    ax1 = fig.add_subplot(gs[0, 0])
    style_ax(ax1, "Total Net Revenue by RFM Segment ($M)")
    g1_s = g1.sort_values("total_net_revenue", ascending=True)
    seg_colors = [CORAL if s == "At Risk" else (TEAL if s in ("Champions", "Loyal Customers") else BLUE) for s in g1_s["rfm_segment"]]
    ax1.barh(g1_s["rfm_segment"], g1_s["total_net_revenue"] / 1e6, color=seg_colors, height=0.6)
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.grid(axis="y", visible=False)
    for i, r in enumerate(g1_s.itertuples()):
        ax1.text(r.total_net_revenue / 1e6 + 0.08, i, f"${r.total_net_revenue/1e6:.2f}M ({r.revenue_share_pct:.1f}%)", va="center", fontsize=8, fontweight="bold", color=NAVY)
    ax1.set_xlim(0, g1_s["total_net_revenue"].max() / 1e6 * 1.32)

    # 2. Customer Count vs Avg CLV
    ax2 = fig.add_subplot(gs[0, 1])
    style_ax(ax2, "Customer Count & Average CLV ($) by Segment")
    g1_c = g1.sort_values("customer_count", ascending=False)
    x = np.arange(len(g1_c))
    ax2.bar(x, g1_c["customer_count"], color=BLUE, alpha=0.85, width=0.55, label="Customers")
    ax2.set_xticks(x)
    ax2.set_xticklabels(g1_c["rfm_segment"], rotation=18, ha="right", fontsize=7.8)
    ax2.set_ylabel("Customer Count", fontsize=8.5, color=BLUE)
    ax2_r = ax2.twinx()
    ax2_r.plot(x, g1_c["avg_monetary_clv"], color=CORAL, marker="o", lw=2.2, label="Avg CLV ($)")
    ax2_r.set_ylabel("Avg CLV ($)", fontsize=8.5, color=CORAL)
    ax2_r.spines["top"].set_visible(False)

    # 3. Recency vs Frequency Sampled Scatter by Segment
    ax3 = fig.add_subplot(gs[1, 0])
    style_ax(ax3, "Recency (Days) vs. Frequency (Orders) — Sampled Customers")
    sample = g2.sample(n=min(2500, len(g2)), random_state=42)
    palette = {
        "Champions": TEAL,
        "Loyal Customers": BLUE,
        "At Risk": CORAL,
        "New & Promising": "#6366F1",
        "Hibernating": "#94A3B8",
        "Need Attention": "#F59E0B",
        "Lost Customers": "#475569",
    }
    for seg_name, grp in sample.groupby("rfm_segment"):
        ax3.scatter(grp["recency_days"], grp["frequency"], s=14, alpha=0.55, label=seg_name, color=palette.get(seg_name, GREY))
    ax3.set_xlabel("Recency (Days Since Last Order)", fontsize=8.5, color=GREY)
    ax3.set_ylabel("Qualifying Orders", fontsize=8.5, color=GREY)
    ax3.legend(frameon=False, fontsize=7.2, ncol=2, loc="upper right")

    # 4. Recommended Business Action Playbook Table
    ax4 = fig.add_subplot(gs[1, 1])
    ax4.set_facecolor(CARD)
    ax4.axis("off")
    ax4.set_title("RFM Segment Playbook & Strategic Action", loc="left", fontsize=11, fontweight="bold", color=NAVY, pad=8)
    playbook = [
        ("Champions", "9.7% cust | 23.8% rev", "VIP early access, referral rewards, zero heavy discounting"),
        ("Loyal Customers", "25.5% cust | 26.7% rev", "Tiered loyalty points, cross-category replenishment bundles"),
        ("At Risk", "21.3% cust | 33.6% rev", "URGENT: Personalized 15% win-back + category restock alerts"),
        ("New & Promising", "17.7% cust | 6.6% rev", "30-day 2nd-order onboarding sequence + Beauty/Home bundles"),
        ("Need Attention", "7.0% cust | 2.6% rev", "Time-limited reactivation offer before 180-day churn cliff"),
        ("Hibernating / Lost", "18.7% cust | 6.8% rev", "Low-cost automated email drip; suppress paid retargeting"),
    ]
    y_pos = 0.88
    for seg, stat, action in playbook:
        ax4.text(0.01, y_pos, seg, fontsize=8.8, fontweight="bold", color=CORAL if seg == "At Risk" else NAVY, transform=ax4.transAxes)
        ax4.text(0.28, y_pos, stat, fontsize=8.0, color=BLUE, transform=ax4.transAxes)
        ax4.text(0.28, y_pos - 0.045, action, fontsize=7.8, color="#334155", transform=ax4.transAxes)
        y_pos -= 0.145

    fig.savefig(SHOTS_DIR / "page_5_rfm_segmentation.png", dpi=160, facecolor=BG)
    plt.close(fig)


def main() -> None:
    SHOTS_DIR.mkdir(parents=True, exist_ok=True)
    page_1_executive_overview()
    page_2_customer_intelligence()
    page_3_retention_cohorts()
    page_4_product_category()
    page_5_rfm_segmentation()
    print(f"Rendered 5 dashboard pages to: {SHOTS_DIR}")


if __name__ == "__main__":
    main()
