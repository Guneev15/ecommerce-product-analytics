"""
Automated Power BI Project (.pbip) Validation Tests
"""

import sys
import unittest
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from validate_powerbi import (  # noqa: E402
    validate_live_dax_if_running,
    validate_report_json,
    validate_tmdl_with_powerbi_dll,
)


class TestPowerBIProject(unittest.TestCase):
    def test_report_json_structure_and_field_bindings(self):
        stats = validate_report_json()
        self.assertEqual(stats["pages"], 5)
        self.assertGreaterEqual(stats["visuals"], 45)
        self.assertEqual(stats["tables"], 8)
        self.assertGreaterEqual(stats["measures"], 30)

    def test_tmdl_deserializes_in_powerbi_engine(self):
        res = validate_tmdl_with_powerbi_dll()
        if res is not None:
            self.assertEqual(res, "8|5")

    def test_live_dax_matches_sql_outputs(self):
        dax = validate_live_dax_if_running()
        if dax is not None:
            sql_out = PROJECT_ROOT / "data" / "processed" / "sql_outputs"
            a1 = pd.read_csv(sql_out / "a1_overall_business_kpis.csv").iloc[0]
            d1 = pd.read_csv(sql_out / "d1_repeat_purchase_overview.csv").iloc[0]
            self.assertAlmostEqual(dax["total_revenue"], float(a1["total_net_revenue"]), places=2)
            self.assertEqual(dax["total_orders"], int(a1["total_qualifying_orders"]))
            self.assertEqual(dax["total_customers"], int(a1["total_active_customers"]))
            self.assertEqual(dax["repeat_customers"], int(d1["repeat_customers"]))


if __name__ == "__main__":
    unittest.main()
