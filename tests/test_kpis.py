"""
Automated Cross-Platform KPI Reconciliation Tests (Phase 9)
"""

import sys
import unittest
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from data_validation import compute_python_kpis  # noqa: E402

SQL_OUT_DIR = PROJECT_ROOT / "data" / "processed" / "sql_outputs"
PBI_DIR = PROJECT_ROOT / "data" / "processed" / "powerbi_star_schema"


class TestKPIReconciliation(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.py = compute_python_kpis()
        cls.a1 = pd.read_csv(SQL_OUT_DIR / "a1_overall_business_kpis.csv").iloc[0]
        cls.d1 = pd.read_csv(SQL_OUT_DIR / "d1_repeat_purchase_overview.csv").iloc[0]
        cls.c1 = pd.read_csv(SQL_OUT_DIR / "c1_clv_distribution_and_top_bottom_deciles.csv").iloc[0]
        cls.e2 = pd.read_csv(SQL_OUT_DIR / "e2_cohort_retention_summary_curve.csv")
        cls.g1 = pd.read_csv(SQL_OUT_DIR / "g1_rfm_segment_summary.csv")

    def test_headline_revenue_and_orders_match_sql(self):
        self.assertAlmostEqual(self.py["total_net_revenue"], float(self.a1["total_net_revenue"]), places=2)
        self.assertAlmostEqual(self.py["gross_completed_sales"], float(self.a1["gross_completed_sales"]), places=2)
        self.assertEqual(self.py["total_qualifying_orders"], int(self.a1["total_qualifying_orders"]))
        self.assertEqual(self.py["total_active_customers"], int(self.a1["total_active_customers"]))
        self.assertAlmostEqual(self.py["average_order_value"], float(self.a1["average_order_value"]), places=2)

    def test_clv_and_repeat_purchase_match_sql(self):
        self.assertAlmostEqual(self.py["avg_historical_clv"], float(self.c1["mean_clv"]), places=2)
        self.assertEqual(self.py["repeat_customers"], int(self.d1["repeat_customers"]))
        self.assertAlmostEqual(self.py["repeat_purchase_rate_pct"], float(self.d1["repeat_purchase_rate_pct"]), places=2)

    def test_rfm_partition_is_exhaustive(self):
        self.assertEqual(int(self.g1["customer_count"].sum()), self.py["total_active_customers"])
        self.assertAlmostEqual(float(self.g1["total_net_revenue"].sum()), self.py["total_net_revenue"], places=1)

    def test_cohort_m0_retention_is_100_percent(self):
        m0 = self.e2.loc[self.e2["month_number"] == 0].iloc[0]
        self.assertEqual(int(m0["total_eligible_customers"]), self.py["total_active_customers"])
        self.assertAlmostEqual(float(m0["weighted_retention_rate_pct"]), 100.0, places=2)

    def test_powerbi_star_schema_revenue_parity(self):
        fact_items = pd.read_csv(PBI_DIR / "fact_order_items.csv")
        pbi_net = round(float(fact_items.loc[fact_items["order_status"] == "Completed", "net_sales"].sum()), 2)
        self.assertAlmostEqual(pbi_net, self.py["total_net_revenue"], places=2)


if __name__ == "__main__":
    unittest.main()
