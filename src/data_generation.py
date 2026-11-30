"""
E-Commerce Transactional Dataset Generator (Phase 2)
----------------------------------------------------
Generates a realistic, reproducible synthetic B2C/B2B2C e-commerce dataset
("NovaCart Retail") spanning 2024-01-01 to 2025-12-31 with 125,000+ line items.

Provenance Note:
    This dataset is 100% synthetically generated using seeded statistical models
    (seed=42) to capture realistic multi-category purchasing frequencies,
    seasonal demand curves, CLV concentration, category-specific retention &
    return behaviors, and intentional raw-data quality anomalies for Phase 3
    cleaning validation.
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
START_DATE = pd.Timestamp("2024-01-01")
END_DATE = pd.Timestamp("2025-12-31")
TOTAL_DAYS = (END_DATE - START_DATE).days + 1  # 731 days (2024 is leap year)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"


def build_product_catalog(rng: np.random.Generator) -> pd.DataFrame:
    """Create a realistic 180-SKU multi-category product catalog."""
    catalog_spec = {
        "Electronics": {
            "subcategories": {
                "Smartphones & Accessories": ["AeroTech", "PulseGear", "NovaTech", "VoltEdge"],
                "Audio & Headphones": ["SoundWave", "AeroTech", "EchoPure", "PulseGear"],
                "Computing & Peripherals": ["NovaTech", "CoreLink", "VoltEdge", "ByteCraft"],
            },
            "price_range": (24.99, 699.99),
            "item_weight": 0.16,
            "return_prob": 0.045,
        },
        "Home & Kitchen": {
            "subcategories": {
                "Small Appliances": ["ChefCraft", "HearthHome", "BrewMaster", "PureLiving"],
                "Cookware & Dining": ["ChefCraft", "CopperOak", "HearthHome", "TableGrace"],
                "Home Organization": ["PureLiving", "NeatSpace", "ModuHome", "CopperOak"],
            },
            "price_range": (19.99, 279.99),
            "item_weight": 0.19,
            "return_prob": 0.040,
        },
        "Apparel & Footwear": {
            "subcategories": {
                "Men's Apparel": ["UrbanThread", "NorthPeak", "VeloStyle", "CottonCraft"],
                "Women's Apparel": ["Loom & Aura", "UrbanThread", "VeloStyle", "SilkHarbor"],
                "Athletic Footwear": ["StridePro", "NorthPeak", "VeloStyle", "PeakRun"],
            },
            "price_range": (22.00, 159.99),
            "item_weight": 0.21,
            "return_prob": 0.115,
        },
        "Beauty & Personal Care": {
            "subcategories": {
                "Skincare": ["GlowBotanics", "DermaPure", "VelvetLeaf", "AuraLab"],
                "Haircare": ["SilkRoot", "GlowBotanics", "PureStrand", "VelvetLeaf"],
                "Fragrance & Grooming": ["AuraLab", "CedarStone", "DermaPure", "NoirEssence"],
            },
            "price_range": (14.50, 74.99),
            "item_weight": 0.20,
            "return_prob": 0.020,
        },
        "Sports & Outdoors": {
            "subcategories": {
                "Fitness Gear": ["IronFlex", "StridePro", "PeakRun", "CoreForm"],
                "Camping & Hiking": ["TrailForge", "NorthPeak", "SummitGear", "TerraCamp"],
                "Cycling Accessories": ["VeloTrack", "TrailForge", "IronFlex", "ApexRide"],
            },
            "price_range": (18.99, 229.99),
            "item_weight": 0.12,
            "return_prob": 0.048,
        },
        "Books & Media": {
            "subcategories": {
                "Business & Tech Books": ["PressCraft", "InsightPub", "CodeBridge", "VertexPress"],
                "Fiction & Lifestyle": ["HarborBooks", "PressCraft", "PageTurner", "MapleHouse"],
                "Stationery & Planners": ["InkCraft", "PaperNote", "DeskStudio", "PageTurner"],
            },
            "price_range": (11.99, 44.99),
            "item_weight": 0.12,
            "return_prob": 0.015,
        },
    }

    adjectives = [
        "Pro", "Essential", "Ultra", "Classic", "Elite", "Compact", "Studio",
        "Everyday", "Signature", "Prime", "Advance", "Smart", "Eco", "Heritage",
    ]
    nouns_by_subcat = {
        "Smartphones & Accessories": ["Fast Charger", "MagSafe Case", "Power Bank", "Screen Shield", "Wireless Dock"],
        "Audio & Headphones": ["ANC Headphones", "Studio Earbuds", "Bluetooth Speaker", "Soundbar", "DAC Amp"],
        "Computing & Peripherals": ["Mechanical Keyboard", "Ergonomic Mouse", "USB-C Hub", "Webcam 4K", "Monitor Stand"],
        "Small Appliances": ["Espresso Maker", "Air Fryer", "Cold Press Juicer", "Electric Kettle", "Hand Blender"],
        "Cookware & Dining": ["Cast Iron Skillet", "Knife Block Set", "Ceramic Bowl Set", "Dutch Oven", "Glass Carafe"],
        "Home Organization": ["Storage Bin Set", "Bamboo Drawer Tray", "Vacuum Seal Bags", "Closet Rack", "Spice Carousel"],
        "Men's Apparel": ["Oxford Shirt", "Chino Pants", "Merino Sweater", "Quilted Vest", "Performance Tee"],
        "Women's Apparel": ["Linen Blazer", "Wrap Midi Dress", "High-Rise Trousers", "Cashmere Cardigan", "Active Leggings"],
        "Athletic Footwear": ["Road Runner Shoe", "Trail Grip Sneaker", "Court Trainer", "Slip-On Walker", "Recovery Slide"],
        "Skincare": ["Hyaluronic Serum", "Barrier Moisturizer", "Vitamin C Drops", "Gentle Cleanser", "SPF 50 Fluid"],
        "Haircare": ["Repair Mask", "Volumizing Shampoo", "Argan Hair Oil", "Leave-In Mist", "Scalp Scrub"],
        "Fragrance & Grooming": ["Eau de Parfum", "Beard Balm Kit", "Botanical Body Wash", "Travel Atomizer", "Shave Cream"],
        "Fitness Gear": ["Adjustable Dumbbells", "Yoga Mat Pro", "Resistance Band Kit", "Foam Roller", "Kettlebell"],
        "Camping & Hiking": ["2-Person Tent", "Insulated Flask", "Trekking Poles", "Sleeping Pad", "Headlamp 600lm"],
        "Cycling Accessories": ["MIPS Helmet", "LED Bike Light Set", "U-Lock Heavy", "Hydration Pack", "Floor Pump"],
        "Business & Tech Books": ["SQL Mastery Guide", "Data Systems Design", "Product Analytics Playbook", "Python Patterns", "Decision Science"],
        "Fiction & Lifestyle": ["Modern Essays", "Nordic Cooking", "Coastal Mystery", "Minimalist Living", "World Atlas"],
        "Stationery & Planners": ["Dotted Journal", "Fountain Pen Set", "Weekly Desk Planner", "Archival Sticky Tabs", "Leather Folio"],
    }

    rows = []
    sku_counter = 1001
    for cat, spec in catalog_spec.items():
        low_p, high_p = spec["price_range"]
        for subcat, brands in spec["subcategories"].items():
            nouns = nouns_by_subcat[subcat]
            for i in range(10):  # 18 subcategories * 10 = 180 products
                brand = brands[i % len(brands)]
                noun = nouns[i % len(nouns)]
                adj = adjectives[(sku_counter + i) % len(adjectives)]
                product_name = f"{brand} {adj} {noun}"
                # Skew prices realistically toward lower-mid end within range
                price = round(low_p + (high_p - low_p) * (rng.beta(1.6, 2.8)), 2)
                rows.append({
                    "product_id": f"PRD-{sku_counter}",
                    "product_name": product_name,
                    "category": cat,
                    "subcategory": subcat,
                    "brand": brand,
                    "catalog_unit_price": price,
                    "base_return_prob": spec["return_prob"],
                    "category_weight": spec["item_weight"],
                })
                sku_counter += 1

    return pd.DataFrame(rows)


def generate_customers(rng: np.random.Generator, n_customers: int = 18500) -> pd.DataFrame:
    """Generate customer master table with realistic locations, segments, and behavioral personas."""
    first_names = [
        "Liam", "Olivia", "Noah", "Emma", "Oliver", "Ava", "Elijah", "Sophia",
        "Mateo", "Isabella", "Lucas", "Mia", "Ethan", "Charlotte", "Daniel", "Amelia",
        "Henry", "Harper", "Sebastian", "Evelyn", "Jack", "Abigail", "Aiden", "Emily",
        "Priya", "Arjun", "Mei", "Kenji", "Sofia", "Carlos", "Nadia", "Omar",
        "Hannah", "Benjamin", "Chloe", "Samuel", "Grace", "David", "Zoe", "Ryan",
    ]
    last_names = [
        "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
        "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
        "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
        "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Patel",
        "Sharma", "Kim", "Chen", "Singh", "Nguyen", "Wright", "King", "Scott", "Torres",
    ]
    locations = [
        ("New York, NY", 0.13), ("Los Angeles, CA", 0.11), ("Chicago, IL", 0.09),
        ("Houston, TX", 0.08), ("Seattle, WA", 0.08), ("San Francisco, CA", 0.08),
        ("Boston, MA", 0.07), ("Austin, TX", 0.07), ("Atlanta, GA", 0.07),
        ("Denver, CO", 0.07), ("Miami, FL", 0.08), ("Phoenix, AZ", 0.07),
    ]
    loc_names = [x[0] for x in locations]
    loc_probs = [x[1] for x in locations]

    segments = ["Consumer", "Home Office", "Corporate"]
    seg_probs = [0.62, 0.24, 0.14]

    # Latent behavior personas drive frequency, timing, and category affinity
    personas = ["Loyal", "Repeat", "OneTime", "AtRiskHighValue"]
    persona_probs = [0.18, 0.31, 0.39, 0.12]

    fn_idx = rng.integers(0, len(first_names), size=n_customers)
    ln_idx = rng.integers(0, len(last_names), size=n_customers)
    names = [f"{first_names[f]} {last_names[l]}" for f, l in zip(fn_idx, ln_idx)]

    cust_locs = rng.choice(loc_names, size=n_customers, p=loc_probs)
    cust_segs = rng.choice(segments, size=n_customers, p=seg_probs)
    cust_personas = rng.choice(personas, size=n_customers, p=persona_probs)

    # Registration dates span 2023-02-01 to 2025-12-15
    # Loyal & AtRiskHighValue skew earlier registration
    reg_offsets = np.zeros(n_customers, dtype=int)
    base_2023 = pd.Timestamp("2023-02-01")
    for i, p in enumerate(cust_personas):
        if p in ("Loyal", "AtRiskHighValue"):
            reg_offsets[i] = int(rng.integers(0, 480))  # 2023-02 to 2024-05
        elif p == "Repeat":
            reg_offsets[i] = int(rng.integers(60, 820))  # 2023-04 to 2025-05
        else:
            reg_offsets[i] = int(rng.integers(240, 1045))  # 2023-10 to 2025-12

    reg_dates = [base_2023 + pd.Timedelta(days=int(d)) for d in reg_offsets]

    return pd.DataFrame({
        "customer_id": [f"CUST-{100001 + i}" for i in range(n_customers)],
        "customer_name": names,
        "customer_location": cust_locs,
        "customer_segment": cust_segs,
        "registration_date": reg_dates,
        "persona": cust_personas,
    })


def seasonal_day_weights() -> np.ndarray:
    """Create daily demand probability weights over 2024-01-01 to 2025-12-31."""
    dates = pd.date_range(START_DATE, END_DATE, freq="D")
    weights = np.ones(len(dates), dtype=float)

    for i, dt in enumerate(dates):
        m = dt.month
        # YoY organic growth (~18% higher baseline in 2025 vs 2024)
        if dt.year == 2025:
            weights[i] *= 1.18
        # Monthly seasonality
        month_mult = {
            1: 0.82, 2: 0.78, 3: 0.94, 4: 0.98, 5: 1.02, 6: 0.96,
            7: 0.91, 8: 0.95, 9: 1.04, 10: 1.10, 11: 1.48, 12: 1.62,
        }[m]
        weights[i] *= month_mult
        # Black Friday / Cyber Monday surge
        if m == 11 and 24 <= dt.day <= 30:
            weights[i] *= 1.35
        # Weekend mild bump (Fri-Sun)
        if dt.dayofweek in (4, 5, 6):
            weights[i] *= 1.12

    return weights / weights.sum()


def generate_transactions(
    rng: np.random.Generator,
    customers: pd.DataFrame,
    catalog: pd.DataFrame,
) -> pd.DataFrame:
    """Simulate realistic orders, line items, fulfillment, and returns."""
    all_dates = pd.date_range(START_DATE, END_DATE, freq="D")
    day_probs = seasonal_day_weights()

    # Pre-index products by category for persona-driven category affinity
    cats = catalog["category"].unique().tolist()
    cat_indices = {c: catalog.index[catalog["category"] == c].to_numpy() for c in cats}

    # Category selection weights per persona (drives genuine retention differences!)
    persona_cat_probs = {
        # Loyalists love Beauty (consumable replenishment), Books, Home & Kitchen
        "Loyal": {
            "Beauty & Personal Care": 0.30,
            "Home & Kitchen": 0.22,
            "Books & Media": 0.18,
            "Apparel & Footwear": 0.12,
            "Sports & Outdoors": 0.10,
            "Electronics": 0.08,
        },
        "Repeat": {
            "Home & Kitchen": 0.23,
            "Beauty & Personal Care": 0.22,
            "Apparel & Footwear": 0.20,
            "Sports & Outdoors": 0.14,
            "Books & Media": 0.11,
            "Electronics": 0.10,
        },
        # OneTime buyers skew heavily toward Electronics & Apparel promos
        "OneTime": {
            "Electronics": 0.29,
            "Apparel & Footwear": 0.28,
            "Sports & Outdoors": 0.15,
            "Home & Kitchen": 0.14,
            "Books & Media": 0.08,
            "Beauty & Personal Care": 0.06,
        },
        # AtRiskHighValue bought high-ticket Electronics & Home early, then churned
        "AtRiskHighValue": {
            "Electronics": 0.32,
            "Home & Kitchen": 0.28,
            "Apparel & Footwear": 0.18,
            "Sports & Outdoors": 0.12,
            "Beauty & Personal Care": 0.06,
            "Books & Media": 0.04,
        },
    }

    payment_methods = ["Credit Card", "Debit Card", "PayPal", "Apple Pay", "Gift Card"]
    payment_probs = [0.46, 0.20, 0.19, 0.09, 0.06]
    discounts = [0.00, 0.05, 0.10, 0.15, 0.20, 0.25]
    disc_probs_normal = [0.64, 0.10, 0.13, 0.08, 0.04, 0.01]
    disc_probs_q4 = [0.44, 0.10, 0.18, 0.15, 0.09, 0.04]

    return_reasons_by_cat = {
        "Apparel & Footwear": (["Size/Fit Issue", "Changed Mind", "Not as Described", "Defective/Damaged"], [0.62, 0.20, 0.12, 0.06]),
        "Electronics": (["Defective/Damaged", "Not as Described", "Changed Mind", "Wrong Item Shipped"], [0.48, 0.22, 0.18, 0.12]),
        "Home & Kitchen": (["Defective/Damaged", "Changed Mind", "Not as Described", "Wrong Item Shipped"], [0.38, 0.28, 0.20, 0.14]),
        "Sports & Outdoors": (["Size/Fit Issue", "Changed Mind", "Defective/Damaged", "Not as Described"], [0.35, 0.28, 0.22, 0.15]),
        "Beauty & Personal Care": (["Wrong Item Shipped", "Defective/Damaged", "Changed Mind", "Not as Described"], [0.35, 0.30, 0.20, 0.15]),
        "Books & Media": (["Defective/Damaged", "Wrong Item Shipped", "Changed Mind"], [0.45, 0.35, 0.20]),
    }

    records = []
    order_seq = 500001
    item_seq = 1000001

    cat_names_arr = catalog["category"].to_numpy()
    subcat_arr = catalog["subcategory"].to_numpy()
    brand_arr = catalog["brand"].to_numpy()
    pid_arr = catalog["product_id"].to_numpy()
    pname_arr = catalog["product_name"].to_numpy()
    price_arr = catalog["catalog_unit_price"].to_numpy()
    ret_prob_arr = catalog["base_return_prob"].to_numpy()

    for cust in customers.itertuples(index=False):
        persona = cust.persona
        seg = cust.customer_segment
        reg_dt = pd.Timestamp(cust.registration_date)

        # Determine number of orders per customer
        if persona == "Loyal":
            n_orders = int(rng.integers(5, 13))
            if seg == "Corporate":
                n_orders += int(rng.integers(1, 5))
        elif persona == "Repeat":
            n_orders = int(rng.integers(2, 5))
        elif persona == "AtRiskHighValue":
            n_orders = int(rng.integers(3, 7))
        else:  # OneTime
            n_orders = 1

        # Determine order dates constrained after registration_date and within [START_DATE, END_DATE]
        earliest_order_dt = max(START_DATE, reg_dt + pd.Timedelta(days=1))
        if earliest_order_dt > END_DATE:
            earliest_order_dt = END_DATE

        if persona == "AtRiskHighValue":
            # Active between START_DATE and 2025-07-15, inactive for last ~5.5+ months
            max_active_dt = pd.Timestamp("2025-07-15")
            if earliest_order_dt > max_active_dt:
                earliest_order_dt = START_DATE + pd.Timedelta(days=int(rng.integers(0, 120)))
            valid_mask = (all_dates >= earliest_order_dt) & (all_dates <= max_active_dt)
        else:
            valid_mask = (all_dates >= earliest_order_dt) & (all_dates <= END_DATE)

        valid_dates = all_dates[valid_mask]
        valid_probs = day_probs[valid_mask]
        valid_probs = valid_probs / valid_probs.sum()

        if persona == "Loyal":
            # First order near earliest, subsequent orders spaced 28-85 days apart
            span = max(1, (valid_dates[-1] - valid_dates[0]).days)
            first_offset = int(rng.integers(0, max(1, min(150, span // 2))))
            order_dates = [valid_dates[0] + pd.Timedelta(days=first_offset)]
            for _ in range(n_orders - 1):
                gap = int(rng.integers(25, 85))
                nxt = order_dates[-1] + pd.Timedelta(days=gap)
                if nxt <= END_DATE:
                    order_dates.append(nxt)
            order_dates = sorted(set(order_dates))
        else:
            chosen_idx = rng.choice(len(valid_dates), size=min(n_orders, len(valid_dates)), replace=False, p=valid_probs)
            order_dates = sorted(pd.Timestamp(valid_dates[idx]) for idx in chosen_idx)

        cat_prob_map = persona_cat_probs[persona]
        cat_prob_vec = [cat_prob_map[c] for c in cats]

        for o_dt in order_dates:
            order_id = f"ORD-{order_seq}"
            order_seq += 1

            # Order status: 3.6% cancelled (slightly higher in Q4 promo rush)
            cancel_prob = 0.045 if o_dt.month in (11, 12) else 0.034
            is_cancelled = rng.random() < cancel_prob
            order_status = "Cancelled" if is_cancelled else "Completed"
            pay_method = rng.choice(payment_methods, p=payment_probs)

            # Multi-item orders: Corporate and Loyal buy slightly larger baskets
            if seg == "Corporate":
                n_items = int(rng.choice([1, 2, 3, 4, 5], p=[0.22, 0.30, 0.25, 0.15, 0.08]))
            elif persona == "Loyal":
                n_items = int(rng.choice([1, 2, 3, 4], p=[0.32, 0.35, 0.22, 0.11]))
            else:
                n_items = int(rng.choice([1, 2, 3, 4], p=[0.48, 0.31, 0.15, 0.06]))

            # Select distinct products in the order (legitimate multi-item order)
            chosen_prod_indices = []
            attempts = 0
            while len(chosen_prod_indices) < n_items and attempts < 20:
                attempts += 1
                chosen_cat = rng.choice(cats, p=cat_prob_vec)
                p_idx = int(rng.choice(cat_indices[chosen_cat]))
                if p_idx not in chosen_prod_indices:
                    chosen_prod_indices.append(p_idx)

            disc_probs = disc_probs_q4 if o_dt.month in (11, 12) else disc_probs_normal

            # Pre-compute order subtotal to set realistic free-shipping threshold ($75)
            item_specs = []
            order_subtotal = 0.0
            for p_idx in chosen_prod_indices:
                if seg == "Corporate":
                    qty = int(rng.choice([1, 2, 3, 4, 5, 8, 10], p=[0.30, 0.24, 0.18, 0.11, 0.08, 0.05, 0.04]))
                elif cat_names_arr[p_idx] in ("Beauty & Personal Care", "Books & Media"):
                    qty = int(rng.choice([1, 2, 3, 4], p=[0.55, 0.28, 0.12, 0.05]))
                else:
                    qty = int(rng.choice([1, 2, 3], p=[0.74, 0.20, 0.06]))

                unit_price = float(price_arr[p_idx])
                disc = float(rng.choice(discounts, p=disc_probs))
                line_total = round(qty * unit_price * (1.0 - disc), 2)
                order_subtotal += line_total
                item_specs.append((p_idx, qty, unit_price, disc, line_total))

            if is_cancelled:
                shipping_cost = 0.00
                shipping_date = pd.NaT
                delivery_status = "Cancelled"
            else:
                shipping_cost = 0.00 if (order_subtotal >= 75.0 or seg == "Corporate") else float(rng.choice([5.99, 7.99, 9.99], p=[0.5, 0.35, 0.15]))
                ship_lag = int(rng.choice([1, 2, 3, 4], p=[0.28, 0.44, 0.20, 0.08]))
                shipping_date = o_dt + pd.Timedelta(days=ship_lag)
                delivery_status = "Delivered"

            for p_idx, qty, unit_price, disc, line_total in item_specs:
                cat_name = cat_names_arr[p_idx]
                ret_status = "No Return"
                ret_qty = 0
                ret_date = pd.NaT
                ret_reason = None

                if not is_cancelled:
                    # Slight bump in returns for heavily discounted Q4 impulse items
                    eff_ret_prob = float(ret_prob_arr[p_idx]) * (1.15 if disc >= 0.15 else 1.0)
                    if rng.random() < eff_ret_prob:
                        ret_qty = int(rng.integers(1, qty + 1))
                        ret_status = "Full Return" if ret_qty == qty else "Partial Return"
                        ret_lag = int(rng.integers(5, 29))
                        ret_date = shipping_date + pd.Timedelta(days=ret_lag)
                        r_list, r_probs = return_reasons_by_cat[cat_name]
                        ret_reason = str(rng.choice(r_list, p=r_probs))

                records.append({
                    "order_item_id": f"OI-{item_seq}",
                    "order_id": order_id,
                    "order_date": o_dt.strftime("%Y-%m-%d"),
                    "order_status": order_status,
                    "customer_id": cust.customer_id,
                    "customer_name": cust.customer_name,
                    "customer_location": cust.customer_location,
                    "customer_segment": seg,
                    "customer_registration_date": reg_dt.strftime("%Y-%m-%d"),
                    "product_id": pid_arr[p_idx],
                    "product_name": pname_arr[p_idx],
                    "category": cat_name,
                    "subcategory": subcat_arr[p_idx],
                    "brand": brand_arr[p_idx],
                    "quantity": qty,
                    "unit_price": unit_price,
                    "discount": disc,
                    "total_sales": line_total,
                    "payment_method": pay_method,
                    "shipping_cost": shipping_cost,
                    "shipping_date": shipping_date.strftime("%Y-%m-%d") if pd.notna(shipping_date) else None,
                    "delivery_status": delivery_status,
                    "return_status": ret_status,
                    "return_quantity": ret_qty,
                    "return_date": ret_date.strftime("%Y-%m-%d") if pd.notna(ret_date) else None,
                    "return_reason": ret_reason,
                })
                item_seq += 1

    return pd.DataFrame(records)


def inject_realistic_anomalies(df: pd.DataFrame, rng: np.random.Generator) -> tuple[pd.DataFrame, dict]:
    """
    Inject controlled, realistic raw-data defects to simulate upstream ingestion issues
    and exercise Phase 3 data-cleaning rules.
    """
    df = df.copy()
    # Cast unit_price to object temporarily so string-formatted "$49.99" anomalies can be injected
    df["unit_price"] = df["unit_price"].astype(object)
    n = len(df)
    log = {"clean_generated_rows": n}

    # 1. Missing customer_location (~0.75%)
    loc_miss_idx = rng.choice(n, size=int(n * 0.0075), replace=False)
    df.loc[loc_miss_idx, "customer_location"] = None
    log["missing_customer_location"] = len(loc_miss_idx)

    # 2. Missing payment_method (~0.5%)
    pay_miss_idx = rng.choice(n, size=int(n * 0.005), replace=False)
    df.loc[pay_miss_idx, "payment_method"] = None
    log["missing_payment_method"] = len(pay_miss_idx)

    # 3. Missing shipping_date on completed orders (~120 rows)
    completed_idx = df.index[df["order_status"] == "Completed"].to_numpy()
    ship_miss_idx = rng.choice(completed_idx, size=120, replace=False)
    df.loc[ship_miss_idx, "shipping_date"] = None
    log["missing_shipping_date_on_completed"] = len(ship_miss_idx)

    # 4. Inconsistent text formatting (whitespace + mixed case) on ~2.5% of rows
    fmt_idx = rng.choice(n, size=int(n * 0.025), replace=False)
    half = len(fmt_idx) // 2
    df.loc[fmt_idx[:half], "category"] = df.loc[fmt_idx[:half], "category"].str.lower() + "  "
    df.loc[fmt_idx[half:], "category"] = " " + df.loc[fmt_idx[half:], "category"].str.upper()
    pay_fmt_idx = rng.choice(n, size=int(n * 0.015), replace=False)
    non_null_pay = df.loc[pay_fmt_idx, "payment_method"].notna()
    df.loc[pay_fmt_idx[non_null_pay], "payment_method"] = " " + df.loc[pay_fmt_idx[non_null_pay], "payment_method"].str.lower() + " "
    log["inconsistent_text_formatting_rows"] = len(fmt_idx) + int(non_null_pay.sum())

    # 5. String-formatted currency in unit_price (~65 rows)
    str_price_idx = rng.choice(n, size=65, replace=False)
    df.loc[str_price_idx, "unit_price"] = df.loc[str_price_idx, "unit_price"].apply(lambda v: f"${float(v):.2f}")
    log["string_currency_unit_price"] = len(str_price_idx)

    # 6. Stale/corrupted total_sales calculation (~80 rows)
    stale_idx = rng.choice(n, size=80, replace=False)
    df.loc[stale_idx, "total_sales"] = (df.loc[stale_idx, "total_sales"].astype(float) + 17.50).round(2)
    log["corrupted_total_sales"] = len(stale_idx)

    # 7. Impossible shipping_date < order_date (~45 completed rows)
    eligible_ship = df.index[(df["order_status"] == "Completed") & (df["shipping_date"].notna())].to_numpy()
    bad_ship_idx = rng.choice(eligible_ship, size=45, replace=False)
    df.loc[bad_ship_idx, "shipping_date"] = (
        pd.to_datetime(df.loc[bad_ship_idx, "order_date"]) - pd.Timedelta(days=3)
    ).dt.strftime("%Y-%m-%d")
    log["invalid_shipping_before_order"] = len(bad_ship_idx)

    # 8. Corrupted negative/zero quantity & negative unit_price (~110 rows -> invalid transactions)
    corrupt_qty_idx = rng.choice(n, size=75, replace=False)
    df.loc[corrupt_qty_idx[:50], "quantity"] = -1
    df.loc[corrupt_qty_idx[50:], "quantity"] = 0
    corrupt_price_idx = rng.choice(np.setdiff1d(np.arange(n), np.concatenate([str_price_idx, corrupt_qty_idx])), size=35, replace=False)
    df.loc[corrupt_price_idx, "unit_price"] = -12.50
    log["corrupt_quantity_rows"] = len(corrupt_qty_idx)
    log["corrupt_negative_price_rows"] = len(corrupt_price_idx)

    # 9. Exact duplicate rows appended (~450 rows)
    dup_idx = rng.choice(n, size=450, replace=False)
    dups = df.iloc[dup_idx].copy()
    df = pd.concat([df, dups], ignore_index=True)
    log["injected_exact_duplicates"] = len(dups)

    # Shuffle rows so duplicates and anomalies appear realistically throughout file
    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    log["final_raw_row_count"] = len(df)
    return df, log


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    catalog = build_product_catalog(rng)
    customers = generate_customers(rng, n_customers=18500)
    clean_df = generate_transactions(rng, customers, catalog)
    raw_df, anomaly_log = inject_realistic_anomalies(clean_df, rng)

    raw_path = RAW_DIR / "ecommerce_raw.csv"
    catalog_path = RAW_DIR / "product_catalog_reference.csv"
    log_path = RAW_DIR / "generation_metadata.json"

    raw_df.to_csv(raw_path, index=False)
    catalog.drop(columns=["base_return_prob", "category_weight"]).to_csv(catalog_path, index=False)

    summary = {
        "seed": SEED,
        "date_range": [START_DATE.strftime("%Y-%m-%d"), END_DATE.strftime("%Y-%m-%d")],
        "raw_rows": int(len(raw_df)),
        "unique_order_ids_raw": int(raw_df["order_id"].nunique()),
        "unique_customer_ids_raw": int(raw_df["customer_id"].nunique()),
        "unique_product_ids_raw": int(raw_df["product_id"].nunique()),
        "anomalies_injected": anomaly_log,
    }
    log_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Generated raw dataset: {raw_path} ({len(raw_df):,} rows)")
    print(f"Unique orders: {summary['unique_order_ids_raw']:,} | Unique customers: {summary['unique_customer_ids_raw']:,}")
    print(f"Metadata saved: {log_path}")


if __name__ == "__main__":
    main()
