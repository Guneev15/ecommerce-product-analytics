"""
Database Builder & ER Diagram Generator (Phase 4)
-------------------------------------------------
Creates a normalized relational SQLite database (`data/processed/ecommerce_analytics.db`)
matching the PostgreSQL schema in `sql/02_create_tables.sql`, loads all 5 processed
tables, builds indexes and analytical views (`sql/11_business_views.sql`), validates
foreign key integrity, and generates `docs/er_diagram.png`.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.patches as patches
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
SQL_DIR = PROJECT_ROOT / "sql"
DOCS_DIR = PROJECT_ROOT / "docs"
DB_PATH = PROCESSED_DIR / "ecommerce_analytics.db"


SQLITE_DDL = """
PRAGMA foreign_keys = OFF;
DROP VIEW IF EXISTS vw_qualifying_order_items;
DROP VIEW IF EXISTS vw_qualifying_orders;
DROP VIEW IF EXISTS vw_customer_summary;
DROP VIEW IF EXISTS vw_product_performance;
DROP VIEW IF EXISTS vw_monthly_kpis;

DROP TABLE IF EXISTS returns;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;
PRAGMA foreign_keys = ON;

CREATE TABLE customers (
    customer_id        TEXT PRIMARY KEY,
    customer_name      TEXT NOT NULL,
    location           TEXT NOT NULL,
    registration_date  TEXT NOT NULL,
    customer_segment   TEXT NOT NULL
);

CREATE TABLE products (
    product_id         TEXT PRIMARY KEY,
    product_name       TEXT NOT NULL,
    category           TEXT NOT NULL,
    subcategory        TEXT NOT NULL,
    brand              TEXT NOT NULL,
    unit_price         REAL NOT NULL CHECK (unit_price > 0)
);

CREATE TABLE orders (
    order_id           TEXT PRIMARY KEY,
    customer_id        TEXT NOT NULL REFERENCES customers(customer_id),
    order_date         TEXT NOT NULL,
    order_status       TEXT NOT NULL CHECK (order_status IN ('Completed', 'Cancelled')),
    payment_method     TEXT NOT NULL,
    shipping_cost      REAL NOT NULL CHECK (shipping_cost >= 0),
    shipping_date      TEXT NULL,
    delivery_status    TEXT NOT NULL CHECK (delivery_status IN ('Delivered', 'Cancelled'))
);

CREATE TABLE order_items (
    order_item_id      TEXT PRIMARY KEY,
    order_id           TEXT NOT NULL REFERENCES orders(order_id),
    product_id         TEXT NOT NULL REFERENCES products(product_id),
    quantity           INTEGER NOT NULL CHECK (quantity > 0),
    unit_price         REAL NOT NULL CHECK (unit_price > 0),
    discount           REAL NOT NULL CHECK (discount >= 0 AND discount <= 1),
    total_sales        REAL NOT NULL CHECK (total_sales >= 0),
    net_sales          REAL NOT NULL CHECK (net_sales >= 0)
);

CREATE TABLE returns (
    return_id          TEXT PRIMARY KEY,
    order_id           TEXT NOT NULL REFERENCES orders(order_id),
    order_item_id      TEXT NOT NULL REFERENCES order_items(order_item_id),
    product_id         TEXT NOT NULL REFERENCES products(product_id),
    return_quantity    INTEGER NOT NULL CHECK (return_quantity > 0),
    return_amount      REAL NOT NULL CHECK (return_amount >= 0),
    return_status      TEXT NOT NULL CHECK (return_status IN ('Partial Return', 'Full Return')),
    return_date        TEXT NOT NULL,
    return_reason      TEXT NOT NULL
);
"""


def build_sqlite_database() -> None:
    """Create SQLite DB, load processed CSVs, apply indexes & views, and verify FK integrity."""
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    try:
        conn.executescript(SQLITE_DDL)

        load_order = ["customers", "products", "orders", "order_items", "returns"]
        for tbl in load_order:
            df = pd.read_csv(PROCESSED_DIR / f"{tbl}.csv")
            df.to_sql(tbl, conn, if_exists="append", index=False, chunksize=5000)
            cnt = conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
            print(f"Loaded table `{tbl}`: {cnt:,} rows")

        # Apply indexes and analytical views
        idx_sql = (SQL_DIR / "04_constraints_and_indexes.sql").read_text(encoding="utf-8")
        views_sql = (SQL_DIR / "11_business_views.sql").read_text(encoding="utf-8")
        conn.executescript(idx_sql)
        conn.executescript(views_sql)

        # Verify foreign key integrity
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        if fk_violations:
            raise RuntimeError(f"Foreign key violations detected: {fk_violations[:5]}")
        print("Foreign key integrity check passed (0 violations).")

        # Quick view smoke check
        view_net = conn.execute("SELECT ROUND(SUM(net_line_revenue), 2) FROM vw_qualifying_order_items").fetchone()[0]
        print(f"View `vw_qualifying_order_items` net revenue: ${view_net:,.2f}")
        conn.commit()
    finally:
        conn.close()


def generate_er_diagram(out_path: Path) -> None:
    """Render a clean, publication-grade Entity-Relationship Diagram PNG."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(14, 8.5), dpi=200)
    fig.patch.set_facecolor("#F5F7FA")
    ax.set_facecolor("#F5F7FA")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    ax.text(
        50, 95.5,
        "NovaCart E-Commerce Analytics — Normalized Relational Schema (3NF)",
        ha="center", va="center", fontsize=15, fontweight="bold", color="#14213D",
    )
    ax.text(
        50, 91.8,
        "5 Core Tables | Enforced Primary & Foreign Keys | Analytical Views Layer",
        ha="center", va="center", fontsize=10, color="#697586",
    )

    def draw_table(x: float, y: float, w: float, title: str, cols: list[tuple[str, str]]) -> dict:
        row_h = 3.2
        header_h = 4.5
        total_h = header_h + len(cols) * row_h + 1.2
        # Card shadow
        ax.add_patch(patches.FancyBboxPatch(
            (x + 0.5, y - total_h - 0.5), w, total_h,
            boxstyle="round,pad=0.3,rounding_size=1.0",
            facecolor="#DCE3EC", edgecolor="none", zorder=1,
        ))
        # Card body
        ax.add_patch(patches.FancyBboxPatch(
            (x, y - total_h), w, total_h,
            boxstyle="round,pad=0.3,rounding_size=1.0",
            facecolor="#FFFFFF", edgecolor="#2878B5", linewidth=1.6, zorder=2,
        ))
        # Header bar
        ax.add_patch(patches.FancyBboxPatch(
            (x, y - header_h), w, header_h,
            boxstyle="round,pad=0.3,rounding_size=1.0",
            facecolor="#14213D", edgecolor="#14213D", zorder=3,
        ))
        ax.text(x + w / 2, y - header_h / 2, title, ha="center", va="center",
                fontsize=11, fontweight="bold", color="#FFFFFF", zorder=4)

        for idx, (col_name, col_meta) in enumerate(cols):
            cy = y - header_h - 1.8 - idx * row_h
            is_pk = "PK" in col_meta
            is_fk = "FK" in col_meta
            color = "#16A6A1" if is_pk else ("#2878B5" if is_fk else "#1F2937")
            weight = "bold" if (is_pk or is_fk) else "normal"
            ax.text(x + 1.4, cy, col_name, ha="left", va="center", fontsize=8.8, fontweight=weight, color=color, zorder=4)
            ax.text(x + w - 1.4, cy, col_meta, ha="right", va="center", fontsize=8.0, color="#697586", zorder=4)

        return {"x": x, "y": y, "w": w, "h": total_h, "cx": x + w / 2, "cy": y - total_h / 2}

    t_cust = draw_table(4, 83, 26, "customers", [
        ("customer_id", "PK VARCHAR(20)"),
        ("customer_name", "VARCHAR(100)"),
        ("location", "VARCHAR(60)"),
        ("registration_date", "DATE"),
        ("customer_segment", "VARCHAR(30)"),
    ])

    t_ord = draw_table(37, 85, 26, "orders", [
        ("order_id", "PK VARCHAR(20)"),
        ("customer_id", "FK -> customers"),
        ("order_date", "DATE"),
        ("order_status", "VARCHAR(20)"),
        ("payment_method", "VARCHAR(30)"),
        ("shipping_cost", "NUMERIC(8,2)"),
        ("shipping_date", "DATE NULL"),
        ("delivery_status", "VARCHAR(20)"),
    ])

    t_prod = draw_table(70, 83, 26, "products", [
        ("product_id", "PK VARCHAR(20)"),
        ("product_name", "VARCHAR(150)"),
        ("category", "VARCHAR(50)"),
        ("subcategory", "VARCHAR(60)"),
        ("brand", "VARCHAR(50)"),
        ("unit_price", "NUMERIC(10,2)"),
    ])

    t_oi = draw_table(37, 45, 26, "order_items", [
        ("order_item_id", "PK VARCHAR(20)"),
        ("order_id", "FK -> orders"),
        ("product_id", "FK -> products"),
        ("quantity", "INTEGER"),
        ("unit_price", "NUMERIC(10,2)"),
        ("discount", "NUMERIC(4,2)"),
        ("total_sales", "NUMERIC(12,2)"),
        ("net_sales", "NUMERIC(12,2)"),
    ])

    t_ret = draw_table(70, 42, 26, "returns", [
        ("return_id", "PK VARCHAR(20)"),
        ("order_id", "FK -> orders"),
        ("order_item_id", "FK -> order_items"),
        ("product_id", "FK -> products"),
        ("return_quantity", "INTEGER"),
        ("return_amount", "NUMERIC(12,2)"),
        ("return_status", "VARCHAR(20)"),
        ("return_date", "DATE"),
        ("return_reason", "VARCHAR(60)"),
    ])

    def connect(p1, p2, label: str, lx_off: float = 0, ly_off: float = 0):
        ax.annotate(
            "", xy=p2, xytext=p1,
            arrowprops=dict(arrowstyle="-|>", color="#2878B5", lw=1.8, shrinkA=2, shrinkB=2),
            zorder=2,
        )
        mx = (p1[0] + p2[0]) / 2 + lx_off
        my = (p1[1] + p2[1]) / 2 + ly_off
        ax.text(mx, my, label, fontsize=8.2, fontweight="bold", color="#14213D",
                bbox=dict(boxstyle="round,pad=0.2", facecolor="#EBF3FA", edgecolor="#2878B5", lw=0.8),
                ha="center", va="center", zorder=5)

    # Relationships
    connect((t_cust["x"] + t_cust["w"], 73), (t_ord["x"], 73), "1 : N", 0, 2.2)
    connect((t_ord["cx"], t_ord["y"] - t_ord["h"]), (t_oi["cx"], t_oi["y"]), "1 : N", 3.5, 0)
    connect((t_prod["cx"], t_prod["y"] - t_prod["h"]), (t_oi["x"] + t_oi["w"], 36), "1 : N", -2.5, 2.0)
    connect((t_oi["x"] + t_oi["w"], 25), (t_ret["x"], 25), "1 : 0..1", 0, 2.2)
    connect((t_prod["x"] + 21, t_prod["y"] - t_prod["h"]), (t_ret["x"] + 21, t_ret["y"]), "1 : N", 4.0, 0)

    # Legend box
    ax.text(
        4, 15,
        "Schema Design Notes:\n"
        "• 3rd Normal Form eliminates product/customer duplication across 127,565 order line items.\n"
        "• Referential integrity enforced via FOREIGN KEY constraints on all fact-to-dimension joins.\n"
        "• 5 reusable analytical views (`vw_*`) standardize revenue, CLV, and cohort definitions.",
        fontsize=8.8, color="#334155", va="top",
        bbox=dict(boxstyle="round,pad=0.6", facecolor="#FFFFFF", edgecolor="#CBD5E1", lw=1.0),
    )

    plt.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)
    print(f"ER diagram generated: {out_path}")


if __name__ == "__main__":
    build_sqlite_database()
    generate_er_diagram(DOCS_DIR / "er_diagram.png")
