"""Local deterministic sample business dataset generators (zero external APIs)."""

import random
from datetime import date, timedelta

import numpy as np
import pandas as pd


class SampleDatasetGenerator:
    """Generates realistic enterprise datasets for Sales, Finance, Customers, Inventory, HR, and Marketing."""

    @staticmethod
    def generate_sales_dataset(rows: int = 500, seed: int = 42) -> pd.DataFrame:
        """Generate realistic multi-region B2B/B2C sales transactions."""
        rng = random.Random(seed)
        np_rng = np.random.default_rng(seed)
        products = [
            ("Cloud Analytics Pro", "Software", 1200.0, 310.0),
            ("Data Pipeline Studio", "Infrastructure", 850.0, 220.0),
            ("AI Forecasting Add-on", "AI & ML", 1500.0, 390.0),
            ("Governance Vault", "Security", 950.0, 250.0),
            ("BI Viewer License", "Software", 350.0, 80.0),
        ]
        regions = ["North America", "Europe", "Asia Pacific", "Latin America"]
        channels = ["Direct", "Partner", "Web"]
        segments = ["Enterprise", "Mid-Market", "SMB"]
        start = date(2025, 1, 1)

        records = []
        for i in range(rows):
            pname, cat, price, cost = products[i % len(products)]
            qty = int(np_rng.integers(1, 15))
            disc_rate = rng.choice([0.0, 0.05, 0.10, 0.15])
            gross = price * qty
            discount = round(gross * disc_rate, 2)
            revenue = round(gross - discount, 2)
            total_cost = round(cost * qty, 2)
            records.append(
                {
                    "order_id": f"ORD-{10000 + i}",
                    "order_date": (start + timedelta(days=i % 365)).isoformat(),
                    "customer_id": f"CUST-{(i % 120) + 1:03d}",
                    "customer_segment": segments[i % len(segments)],
                    "product_name": pname,
                    "category": cat,
                    "region": regions[i % len(regions)],
                    "channel": channels[i % len(channels)],
                    "quantity": qty,
                    "unit_price": price,
                    "discount": discount,
                    "revenue": revenue,
                    "cost": total_cost,
                    "profit": round(revenue - total_cost, 2),
                }
            )
        return pd.DataFrame(records)

    @staticmethod
    def generate_customers_dataset(rows: int = 250, seed: int = 42) -> pd.DataFrame:
        """Generate customer lifecycle, tenure, spend, and churn-indicator dataset."""
        rng = random.Random(seed)
        segments = ["Enterprise", "Mid-Market", "SMB"]
        regions = ["North America", "Europe", "Asia Pacific", "Latin America"]
        records = []
        for i in range(rows):
            tenure = rng.randint(1, 60)
            monthly_spend = round(rng.uniform(120.0, 4800.0), 2)
            support_tickets = rng.randint(0, 12)
            nps = rng.randint(1, 10)
            churn_prob = 0.08 + (0.25 if support_tickets > 6 else 0.0) + (0.22 if nps <= 4 else 0.0) - (0.003 * tenure)
            churned = 1 if rng.random() < max(0.02, min(0.85, churn_prob)) else 0
            records.append(
                {
                    "customer_id": f"CUST-{i + 1:03d}",
                    "segment": segments[i % len(segments)],
                    "region": regions[i % len(regions)],
                    "tenure_months": tenure,
                    "monthly_spend": monthly_spend,
                    "lifetime_value": round(monthly_spend * tenure * 0.92, 2),
                    "support_tickets": support_tickets,
                    "nps_score": nps,
                    "churned": churned,
                }
            )
        return pd.DataFrame(records)

    @staticmethod
    def generate_inventory_dataset(rows: int = 120, seed: int = 42) -> pd.DataFrame:
        """Generate SKU-level inventory, reorder point, and lead time dataset."""
        rng = random.Random(seed)
        warehouses = ["WH-US-EAST", "WH-EU-WEST", "WH-APAC-SG"]
        categories = ["Hardware", "Networking", "Storage", "Peripherals"]
        records = []
        for i in range(rows):
            stock = rng.randint(0, 450)
            reorder = rng.randint(40, 120)
            daily_demand = round(rng.uniform(2.0, 25.0), 1)
            unit_cost = round(rng.uniform(25.0, 600.0), 2)
            records.append(
                {
                    "sku": f"SKU-{1000 + i}",
                    "warehouse": warehouses[i % len(warehouses)],
                    "category": categories[i % len(categories)],
                    "stock_on_hand": stock,
                    "reorder_point": reorder,
                    "avg_daily_demand": daily_demand,
                    "lead_time_days": rng.randint(3, 21),
                    "unit_cost": unit_cost,
                    "inventory_value": round(stock * unit_cost, 2),
                }
            )
        return pd.DataFrame(records)

    @staticmethod
    def generate_employees_dataset(rows: int = 150, seed: int = 42) -> pd.DataFrame:
        """Generate workforce analytics dataset (salary, tenure, performance, attrition)."""
        rng = random.Random(seed)
        depts = ["Engineering", "Sales", "Marketing", "Finance", "Operations", "HR"]
        records = []
        for i in range(rows):
            tenure = round(rng.uniform(0.5, 12.0), 1)
            salary = round(rng.uniform(55000.0, 185000.0), 2)
            perf = round(rng.uniform(2.2, 5.0), 2)
            records.append(
                {
                    "employee_id": f"EMP-{1000 + i}",
                    "department": depts[i % len(depts)],
                    "tenure_years": tenure,
                    "annual_salary": salary,
                    "performance_score": perf,
                    "training_hours": rng.randint(8, 80),
                    "attrition": 1 if (perf < 2.8 and rng.random() < 0.45) else 0,
                }
            )
        return pd.DataFrame(records)

    @staticmethod
    def generate_marketing_dataset(rows: int = 80, seed: int = 42) -> pd.DataFrame:
        """Generate marketing campaign spend, impressions, clicks, and conversions."""
        rng = random.Random(seed)
        channels = ["Search", "Social", "Email", "Events", "Content"]
        records = []
        for i in range(rows):
            spend = round(rng.uniform(1500.0, 35000.0), 2)
            impressions = rng.randint(15000, 450000)
            clicks = int(impressions * rng.uniform(0.015, 0.06))
            conversions = int(clicks * rng.uniform(0.03, 0.14))
            revenue = round(conversions * rng.uniform(180.0, 620.0), 2)
            records.append(
                {
                    "campaign_id": f"CMP-{200 + i}",
                    "channel": channels[i % len(channels)],
                    "spend": spend,
                    "impressions": impressions,
                    "clicks": clicks,
                    "conversions": conversions,
                    "attributed_revenue": revenue,
                }
            )
        return pd.DataFrame(records)
