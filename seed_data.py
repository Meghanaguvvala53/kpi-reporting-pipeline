"""
Generates sample transactional data for a B2B SaaS company.
Three CSVs: sales, customers, products.
Run once to populate data/ before the pipeline runs.
"""

import random
import csv
from datetime import date, timedelta
from pathlib import Path

random.seed(7)
DATA = Path(__file__).parent / "data"
DATA.mkdir(exist_ok=True)

SEGMENTS   = ["Enterprise", "Mid-Market", "SMB"]
REGIONS    = ["North America", "Europe", "APAC", "LATAM"]
CATEGORIES = ["Analytics", "Automation", "Security", "Integration", "Support"]
PRODUCTS   = [
    ("PRD-001", "Analytics Pro",      "Analytics",   299.0),
    ("PRD-002", "Analytics Basic",    "Analytics",   99.0),
    ("PRD-003", "AutoFlow",           "Automation",  199.0),
    ("PRD-004", "SecureVault",        "Security",    399.0),
    ("PRD-005", "ConnectHub",         "Integration", 149.0),
    ("PRD-006", "Support Plus",       "Support",     79.0),
    ("PRD-007", "Analytics Enterprise","Analytics",  599.0),
    ("PRD-008", "AutoFlow Pro",       "Automation",  349.0),
]
N_CUSTOMERS = 300
START_DATE  = date(2024, 1, 1)
END_DATE    = date(2024, 12, 31)


def make_customers():
    rows = []
    for i in range(1, N_CUSTOMERS + 1):
        signup = START_DATE + timedelta(days=random.randint(0, 270))
        churn  = None
        # ~15% churn rate
        if random.random() < 0.15:
            churn = signup + timedelta(days=random.randint(30, 300))
            if churn > END_DATE:
                churn = None
        rows.append({
            "customer_id": f"C{i:04d}",
            "name": f"Company {i}",
            "segment": random.choice(SEGMENTS),
            "region": random.choice(REGIONS),
            "signup_date": signup.isoformat(),
            "churn_date": churn.isoformat() if churn else None,
        })
    return rows


def make_sales(customers):
    rows = []
    sale_id = 1
    for cust in customers:
        signup = date.fromisoformat(cust["signup_date"])
        churn  = date.fromisoformat(cust["churn_date"]) if cust["churn_date"] else END_DATE
        # number of purchases per customer
        n = random.randint(1, 8)
        for _ in range(n):
            sale_date = signup + timedelta(days=random.randint(0, (churn - signup).days))
            if sale_date > END_DATE:
                continue
            prd_id, prd_name, category, unit_price = random.choice(PRODUCTS)
            qty = random.randint(1, 20)
            discount = round(random.choice([0, 0, 0, 0.05, 0.10, 0.15]), 2)
            revenue  = round(qty * unit_price * (1 - discount), 2)
            cost     = round(revenue * random.uniform(0.30, 0.50), 2)
            rows.append({
                "sale_id":      f"S{sale_id:06d}",
                "sale_date":    sale_date.isoformat(),
                "customer_id":  cust["customer_id"],
                "product_id":   prd_id,
                "product_name": prd_name,
                "category":     category,
                "quantity":     qty,
                "unit_price":   unit_price,
                "discount_pct": discount,
                "revenue":      revenue,
                "cost":         cost,
            })
            sale_id += 1
    return rows


def write(rows, name):
    p = DATA / name
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader(); w.writerows(rows)
    print(f"  {name}: {len(rows):,} rows")


def run():
    print("seeding data...")
    products = [{"product_id": p[0], "name": p[1],
                 "category": p[2], "unit_price": p[3]} for p in PRODUCTS]
    customers = make_customers()
    sales = make_sales(customers)
    write(products,  "products.csv")
    write(customers, "customers.csv")
    write(sales,     "sales.csv")
    print(f"done.")


if __name__ == "__main__":
    run()
