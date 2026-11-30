"""
Automated Data Quality & Relational Integrity Tests (Phase 9)
"""

import sqlite3
import unittest
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DB_PATH = PROCESSED_DIR / "ecommerce_analytics.db"


class TestDataQuality(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.customers = pd.read_csv(PROCESSED_DIR / "customers.csv")
        cls.products = pd.read_csv(PROCESSED_DIR / "products.csv")
        cls.orders = pd.read_csv(PROCESSED_DIR / "orders.csv")
        cls.order_items = pd.read_csv(PROCESSED_DIR / "order_items.csv")
        cls.returns = pd.read_csv(PROCESSED_DIR / "returns.csv")

    def test_minimum_transaction_scale(self):
        self.assertGreaterEqual(len(self.order_items), 100_000, "Must exceed 100,000 clean transactional line items")

    def test_primary_key_uniqueness(self):
        self.assertTrue(self.customers["customer_id"].is_unique)
        self.assertTrue(self.products["product_id"].is_unique)
        self.assertTrue(self.orders["order_id"].is_unique)
        self.assertTrue(self.order_items["order_item_id"].is_unique)
        self.assertTrue(self.returns["return_id"].is_unique)

    def test_required_non_null_fields(self):
        for col in ["customer_id", "customer_name", "location", "registration_date", "customer_segment"]:
            self.assertEqual(self.customers[col].isna().sum(), 0, f"Nulls in customers.{col}")
        for col in ["order_id", "customer_id", "order_date", "order_status", "payment_method", "shipping_cost"]:
            self.assertEqual(self.orders[col].isna().sum(), 0, f"Nulls in orders.{col}")
        completed_orders = self.orders[self.orders["order_status"] == "Completed"]
        self.assertEqual(completed_orders["shipping_date"].isna().sum(), 0, "Completed orders must have shipping_date")

    def test_foreign_key_referential_integrity(self):
        self.assertTrue(set(self.orders["customer_id"]).issubset(set(self.customers["customer_id"])))
        self.assertTrue(set(self.order_items["order_id"]).issubset(set(self.orders["order_id"])))
        self.assertTrue(set(self.order_items["product_id"]).issubset(set(self.products["product_id"])))
        self.assertTrue(set(self.returns["order_item_id"]).issubset(set(self.order_items["order_item_id"])))

        conn = sqlite3.connect(DB_PATH)
        fk_violations = conn.execute("PRAGMA foreign_key_check;").fetchall()
        conn.close()
        self.assertEqual(len(fk_violations), 0)

    def test_monetary_and_quantity_business_rules(self):
        self.assertTrue((self.order_items["quantity"] > 0).all())
        self.assertTrue((self.order_items["unit_price"] > 0).all())
        self.assertTrue(((self.order_items["discount"] >= 0) & (self.order_items["discount"] <= 1)).all())
        expected_total = (
            self.order_items["quantity"] * self.order_items["unit_price"] * (1.0 - self.order_items["discount"])
        ).round(2)
        max_diff = (self.order_items["total_sales"] - expected_total).abs().max()
        self.assertLessEqual(max_diff, 0.01)

    def test_shipping_dates_valid_after_order_date(self):
        comp = self.orders[self.orders["order_status"] == "Completed"].copy()
        od = pd.to_datetime(comp["order_date"])
        sd = pd.to_datetime(comp["shipping_date"])
        self.assertTrue((sd >= od).all())


if __name__ == "__main__":
    unittest.main()
