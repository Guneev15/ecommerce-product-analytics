"""
Builds `notebooks/exploratory_data_analysis.ipynb` using nbformat.
Executed via `jupyter nbconvert --to notebook --execute --inplace`.
"""

from pathlib import Path
import nbformat as nbf

NB_PATH = Path(__file__).resolve().parent.parent / "notebooks" / "exploratory_data_analysis.ipynb"
NB_PATH.parent.mkdir(parents=True, exist_ok=True)

nb = nbf.v4.new_notebook()
cells = []

cells.append(nbf.v4.new_markdown_cell("""# Exploratory Data Analysis (EDA) — NovaCart E-Commerce Analytics

**Scope**: 24 months of cleaned transactional data (`2024-01-01` to `2025-12-31`), normalized into 5 relational tables (`customers`, `products`, `orders`, `order_items`, `returns`).

**Objectives**:
1. Validate dataset scale, schema, and distributions after Phase 3 cleaning.
2. Explore order-level, basket-level, and customer-level spending distributions (including Pareto / CLV concentration).
3. Analyze monthly seasonality, day-of-week patterns, and category mix.
4. Visualize Cohort Retention heatmaps, Repeat Purchase drivers, RFM segments, and Return Rate leakage.
"""))

cells.append(nbf.v4.new_code_cell("""import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

sns.set_theme(style="whitegrid")
plt.rcParams["figure.figsize"] = (11, 5)
plt.rcParams["axes.titlesize"] = 12
plt.rcParams["axes.titleweight"] = "bold"

NAVY, BLUE, TEAL, CORAL = "#14213D", "#2878B5", "#16A6A1", "#E07A5F"

ROOT = Path("..").resolve()
DB_PATH = ROOT / "data" / "processed" / "ecommerce_analytics.db"
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA temp_store = MEMORY;")

customers = pd.read_sql_query("SELECT * FROM customers", conn)
products = pd.read_sql_query("SELECT * FROM products", conn)
orders = pd.read_sql_query("SELECT * FROM orders", conn)
order_items = pd.read_sql_query("SELECT * FROM order_items", conn)
returns = pd.read_sql_query("SELECT * FROM returns", conn)
cust_summary = pd.read_sql_query("SELECT * FROM vw_customer_summary", conn)
qoi = pd.read_sql_query("SELECT * FROM vw_qualifying_order_items", conn)
conn.close()

print(f"Customers: {len(customers):,} | Products: {len(products):,} | Orders: {len(orders):,}")
print(f"Order Items: {len(order_items):,} | Returns: {len(returns):,}")
print(f"Qualifying Net Revenue: ${qoi['net_line_revenue'].sum():,.2f}")
"""))

cells.append(nbf.v4.new_markdown_cell("## 1. Numerical Distributions & Basket Economics"))

cells.append(nbf.v4.new_code_cell("""qual_orders = qoi.groupby("order_id").agg(
    order_net_revenue=("net_line_revenue", "sum"),
    total_units=("quantity", "sum"),
    line_items=("order_item_id", "count"),
    customer_segment=("customer_segment", "first"),
    order_month=("order_month", "first"),
).reset_index()

display(qual_orders[["order_net_revenue", "total_units", "line_items"]].describe().round(2))

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
sns.histplot(qual_orders["order_net_revenue"].clip(upper=1500), bins=45, color=BLUE, ax=axes[0], kde=True)
axes[0].axvline(qual_orders["order_net_revenue"].mean(), color=CORAL, ls="--", lw=2, label=f"Mean: ${qual_orders['order_net_revenue'].mean():.2f}")
axes[0].axvline(qual_orders["order_net_revenue"].median(), color=TEAL, ls="-.", lw=2, label=f"Median: ${qual_orders['order_net_revenue'].median():.2f}")
axes[0].set_title("Order Net Revenue Distribution (Clipped at $1,500)")
axes[0].set_xlabel("Order Net Revenue ($)")
axes[0].legend()

sns.boxplot(data=qual_orders[qual_orders["order_net_revenue"] <= 2000], x="customer_segment", y="order_net_revenue", palette=[BLUE, NAVY, TEAL], ax=axes[1])
axes[1].set_title("Order Net Revenue by Customer Account Segment")
axes[1].set_xlabel("Customer Segment")
axes[1].set_ylabel("Order Net Revenue ($)")
plt.tight_layout()
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("## 2. Monthly Revenue Seasonality & YoY Growth"))

cells.append(nbf.v4.new_code_cell("""monthly = qual_orders.groupby("order_month").agg(
    orders=("order_id", "count"),
    net_revenue=("order_net_revenue", "sum"),
    aov=("order_net_revenue", "mean"),
).reset_index()
monthly["year"] = monthly["order_month"].str[:4]
monthly["month_num"] = monthly["order_month"].str[5:7].astype(int)

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
for yr, col in [("2024", BLUE), ("2025", TEAL)]:
    sub = monthly[monthly["year"] == yr]
    axes[0].plot(sub["month_num"], sub["net_revenue"] / 1e6, marker="o", lw=2.3, color=col, label=yr)
axes[0].set_title("Monthly Net Revenue Comparison: 2024 vs. 2025")
axes[0].set_xlabel("Calendar Month")
axes[0].set_ylabel("Net Revenue ($M)")
axes[0].set_xticks(range(1, 13))
axes[0].legend()

cat_rev = qoi.groupby("category").agg(
    net_revenue=("net_line_revenue", "sum"),
    unit_return_pct=("return_quantity", lambda s: s.sum() / qoi.loc[s.index, "quantity"].sum() * 100),
).sort_values("net_revenue", ascending=True)
axes[1].barh(cat_rev.index, cat_rev["net_revenue"] / 1e6, color=NAVY)
axes[1].set_title("Net Revenue by Product Category ($M)")
axes[1].set_xlabel("Net Revenue ($M)")
plt.tight_layout()
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("## 3. Customer Lifetime Value (CLV) Concentration & Lorenz Curve"))

cells.append(nbf.v4.new_code_cell("""clv_sorted = np.sort(cust_summary["historical_clv"].values)
cum_cust_pct = np.arange(1, len(clv_sorted) + 1) / len(clv_sorted) * 100
cum_rev_pct = np.cumsum(clv_sorted) / clv_sorted.sum() * 100

top_10_rev_share = 100 - np.interp(90, cum_cust_pct, cum_rev_pct)
top_20_rev_share = 100 - np.interp(80, cum_cust_pct, cum_rev_pct)
print(f"Top 10% of customers generate {top_10_rev_share:.2f}% of total net revenue.")
print(f"Top 20% of customers generate {top_20_rev_share:.2f}% of total net revenue.")

fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
axes[0].plot(cum_cust_pct, cum_rev_pct, color=NAVY, lw=2.5, label="Actual CLV Lorenz Curve")
axes[0].plot([0, 100], [0, 100], color="gray", ls="--", label="Line of Equality")
axes[0].fill_between(cum_cust_pct, cum_rev_pct, cum_cust_pct, color=TEAL, alpha=0.15)
axes[0].set_title("Customer Lifetime Value Lorenz Curve")
axes[0].set_xlabel("Cumulative % of Customers (Lowest -> Highest CLV)")
axes[0].set_ylabel("Cumulative % of Net Revenue")
axes[0].legend()

sns.histplot(cust_summary["historical_clv"].clip(upper=5000), bins=45, color=TEAL, ax=axes[1])
axes[1].axvline(cust_summary["historical_clv"].mean(), color=CORAL, ls="--", lw=2, label=f"Mean: ${cust_summary['historical_clv'].mean():,.2f}")
axes[1].axvline(cust_summary["historical_clv"].median(), color=NAVY, ls="-.", lw=2, label=f"Median: ${cust_summary['historical_clv'].median():,.2f}")
axes[1].set_title("Customer Historical CLV Distribution (Clipped at $5,000)")
axes[1].set_xlabel("24-Month Historical Net CLV ($)")
axes[1].legend()
plt.tight_layout()
plt.show()
"""))

cells.append(nbf.v4.new_markdown_cell("## 4. Cohort Retention Heatmap & Return Rate Diagnostics"))

cells.append(nbf.v4.new_code_cell("""sql_out = ROOT / "data" / "processed" / "sql_outputs"
cohort_df = pd.read_csv(sql_out / "e1_monthly_cohort_retention_matrix.csv")
rfm_summary = pd.read_csv(sql_out / "g1_rfm_segment_summary.csv")
ret_cat = pd.read_csv(sql_out / "i2_returns_by_category.csv")

piv = cohort_df[(cohort_df["cohort_month"] <= "2024-12") & (cohort_df["month_number"] <= 12)].pivot(
    index="cohort_month", columns="month_number", values="retention_rate_pct"
)

fig, axes = plt.subplots(1, 2, figsize=(14, 5.2), gridspec_kw={"width_ratios": [1.3, 1.0]})
sns.heatmap(piv, annot=True, fmt=".0f", cmap="YlGnBu", cbar=False, ax=axes[0], vmin=0, vmax=35, annot_kws={"size": 8})
axes[0].set_title("2024 Cohort Monthly Retention Matrix (%)")
axes[0].set_xlabel("Months Since First Purchase")
axes[0].set_ylabel("Cohort Month")

ret_sorted = ret_cat.sort_values("unit_return_rate_pct", ascending=True)
axes[1].barh(ret_sorted["category"], ret_sorted["unit_return_rate_pct"], color=[CORAL if v > 5 else BLUE for v in ret_sorted["unit_return_rate_pct"]])
axes[1].set_title("Unit Return Rate (%) by Category")
axes[1].set_xlabel("Unit Return Rate (%)")
plt.tight_layout()
plt.show()

display(rfm_summary)
"""))

nb["cells"] = cells
nbf.write(nb, NB_PATH)
print(f"Notebook written: {NB_PATH}")
