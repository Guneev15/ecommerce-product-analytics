"""
SQL Analysis Execution Runner (Phase 5)
---------------------------------------
Parses all named `-- @query: <name>` blocks across `sql/05` through `sql/10`,
executes every query against `data/processed/ecommerce_analytics.db`, validates
execution success, saves CSV results to `data/processed/sql_outputs/`, and
prints a concise audit summary.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SQL_DIR = PROJECT_ROOT / "sql"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "ecommerce_analytics.db"
OUT_DIR = PROJECT_ROOT / "data" / "processed" / "sql_outputs"

SQL_FILES = [
    "05_exploratory_analysis.sql",
    "06_customer_analysis.sql",
    "07_revenue_analysis.sql",
    "08_repeat_purchase_analysis.sql",
    "09_cohort_retention.sql",
    "10_rfm_segmentation.sql",
]


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Split a SQL file by `-- @query: <name>` markers into executable queries."""
    pattern = re.compile(r"^--\s*@query:\s*([a-zA-Z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries = []
    for i, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        body = sql_text[start:end].strip()
        if body:
            queries.append((name, body))
    return queries


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA temp_store = MEMORY;")
    conn.execute("PRAGMA cache_size = -131072;")
    executed = 0

    try:
        for fname in SQL_FILES:
            fpath = SQL_DIR / fname
            sql_text = fpath.read_text(encoding="utf-8")
            queries = parse_named_queries(sql_text)
            for q_name, q_sql in queries:
                df = pd.read_sql_query(q_sql, conn)
                out_csv = OUT_DIR / f"{q_name}.csv"
                df.to_csv(out_csv, index=False)
                executed += 1
                print(f"[{fname}] {q_name}: {len(df):,} rows -> {out_csv.name}")
    finally:
        conn.close()

    print(f"\nAll {executed} SQL analysis queries executed and exported successfully.")


if __name__ == "__main__":
    main()
