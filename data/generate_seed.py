#!/usr/bin/env python3
"""
Seed data generator - Madar Electronics
AI Sales Analyst (Mazen Analytics).

- Deterministic: same output on every run (fixed random seed).
- Period: September-November 2026 (3 full calendar months), so that
  "last month" in December 2026 = November 2026, and
  "last two full months" = October + November 2026.
- 60 fake customers, 24 products, ~340 orders, 2 sales channels
  (branch/online), 4 branches, ~6% cancelled orders, item-level
  discounts and returns.
- Outputs: sql/03_seed.sql + data/seed_data.json (for verification).
- All names and data are completely fake; no real customer data.

Run:  python3 data/generate_seed.py
"""

import json
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 20261246  # chosen to give realistic positive monthly growth
ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Company constants (match the RAG documents)
# ---------------------------------------------------------------------------
BRANCHES = ["Nasr City Branch", "Mohandessin Branch",
            "Alexandria Branch", "Mansoura Branch"]
CITIES = ["Cairo", "Giza", "Alexandria", "Mansoura",
          "Tanta", "Assiut", "Zagazig", "Ismailia"]

FIRST_NAMES = [
    "Ahmed", "Mohamed", "Mahmoud", "Omar", "Youssef", "Karim", "Tarek",
    "Hossam", "Walid", "Sherif", "Mostafa", "Khaled", "Amr", "Hesham",
    "Sameh", "Fatma", "Mariam", "Sara", "Nourhan", "Heba", "Dina", "Rana",
    "Mona", "Aya", "Esraa", "Hoda", "Salma", "Reem", "Nadia", "Asmaa",
]
LAST_NAMES = [
    "Hassan", "Ali", "Ibrahim", "El Sayed", "Abdel Rahman", "El Shazly",
    "Naggar", "Habib", "Mansour", "Osman", "Farhat", "Zaki", "Rashad",
    "El Naggar", "Salama", "Badawy",
]

# (sku, name, category, current price in EGP, popularity weight)
PRODUCTS = [
    ("MOB-001", "Samsung Galaxy A55", "Mobiles", 18999, 10),
    ("MOB-002", "Redmi Note 13", "Mobiles", 9499, 12),
    ("MOB-003", "iPhone 15", "Mobiles", 44999, 5),
    ("MOB-004", "Oppo Reno 11", "Mobiles", 13499, 8),
    ("LAP-001", "Lenovo IdeaPad 3 Laptop", "Laptops", 26499, 6),
    ("LAP-002", "HP Pavilion 15 Laptop", "Laptops", 32999, 5),
    ("LAP-003", "Apple MacBook Air M2", "Laptops", 54999, 3),
    ("LAP-004", "Dell Inspiron 3530 Laptop", "Laptops", 23999, 6),
    ("TV-001", "Samsung 55-inch 4K TV", "TVs", 27999, 5),
    ("TV-002", "LG 43-inch TV", "TVs", 17499, 6),
    ("TV-003", "Tornado 32-inch TV", "TVs", 8999, 7),
    ("HOM-001", "Sharp 16 cu ft Refrigerator", "Home Appliances", 38999, 3),
    ("HOM-002", "LG 9 kg Washing Machine", "Home Appliances", 27499, 4),
    ("HOM-003", "Carrier 1.5 HP Air Conditioner", "Home Appliances", 31999, 4),
    ("HOM-004", "Samsung 28L Microwave", "Home Appliances", 7499, 6),
    ("AUD-001", "Sony WH-1000XM5 Headphones", "Audio", 12499, 6),
    ("AUD-002", "AirPods Pro", "Audio", 10999, 8),
    ("AUD-003", "JBL Flip 6 Speaker", "Audio", 5499, 7),
    ("ACC-001", "65W Fast Charger", "Accessories", 899, 14),
    ("ACC-002", "Phone Protective Case", "Accessories", 349, 14),
    ("ACC-003", "Braided USB-C Cable", "Accessories", 449, 12),
    ("ACC-004", "Logitech Wireless Mouse", "Accessories", 1299, 9),
    ("ACC-005", "RGB Mechanical Keyboard", "Accessories", 2499, 6),
    ("ACC-006", "1TB External Hard Drive", "Accessories", 3199, 7),
]

# Target orders per month (gradual growth, to test trend and comparison)
ORDERS_PER_MONTH = {(2026, 9): 102, (2026, 10): 114, (2026, 11): 126}
CANCEL_RATE = 0.06
ONLINE_RATE = 0.45
DISCOUNT_RATE = 0.25   # share of items that get a discount
RETURN_RATE = 0.06     # share of items that get a return


def build_data():
    """Build all data and return it as a dict (used by the SQL writer
    and by the verification tool)."""
    rng = random.Random(SEED)

    customers = []
    used_names = set()
    cid = 1
    while len(customers) < 60:
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        if name in used_names:
            continue
        used_names.add(name)
        customers.append({
            "id": cid,
            "full_name": name,
            "city": rng.choice(CITIES),
            "email": f"customer{cid:03d}@example.com",
            "phone": f"0100{cid:07d}",
        })
        cid += 1

    products = [
        {"id": i + 1, "sku": sku, "name": name, "category": cat, "current_price": price}
        for i, (sku, name, cat, price, _w) in enumerate(PRODUCTS)
    ]
    weights = [p[4] for p in PRODUCTS]

    orders = []
    order_items = []
    oid = 1
    iid = 1
    for (year, month), target in sorted(ORDERS_PER_MONTH.items()):
        first = date(year, month, 1)
        next_month = date(year + (month == 12), month % 12 + 1, 1)
        days_in_month = (next_month - first).days
        for _ in range(target):
            day = first + timedelta(days=rng.randrange(days_in_month))
            hour = rng.randint(9, 22)
            minute = rng.choice([0, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
            channel = "online" if rng.random() < ONLINE_RATE else "branch"
            status = "cancelled" if rng.random() < CANCEL_RATE else "completed"
            orders.append({
                "id": oid,
                "customer_id": rng.randint(1, len(customers)),
                "order_date": f"{day.isoformat()} {hour:02d}:{minute:02d}:00+02",
                "order_day": day.isoformat(),
                "status": status,
                "channel": channel,
                "branch": None if channel == "online" else rng.choice(BRANCHES),
            })

            n_items = rng.choices([1, 2, 3, 4], weights=[55, 28, 12, 5])[0]
            chosen = set()
            for _ in range(n_items):
                pid = rng.choices(range(1, len(products) + 1), weights=weights)[0]
                if pid in chosen:
                    continue
                chosen.add(pid)
                product = products[pid - 1]
                qty = rng.choices([1, 2, 3], weights=[82, 14, 4])[0]
                # Historical price near current price (+/-4%), rounded to 10 EGP
                factor = rng.uniform(0.96, 1.04)
                unit_price = round(product["current_price"] * factor / 10) * 10
                gross = qty * unit_price
                discount = 0
                if rng.random() < DISCOUNT_RATE:
                    discount = round(gross * rng.uniform(0.05, 0.15) / 10) * 10
                ret = 0
                if status == "completed" and rng.random() < RETURN_RATE:
                    # Partial or full return of the item value after discount
                    ret = round((gross - discount) * rng.choice([0.5, 1.0]) / 10) * 10
                    ret = min(ret, gross - discount)
                order_items.append({
                    "id": iid,
                    "order_id": oid,
                    "product_id": pid,
                    "quantity": qty,
                    "unit_price": unit_price,
                    "discount_amount": discount,
                    "return_amount": ret,
                })
                iid += 1
            oid += 1

    return {"customers": customers, "products": products,
            "orders": orders, "order_items": order_items}


def sql_escape(value):
    if value is None:
        return "null"
    if isinstance(value, (int, float)):
        return str(value)
    return "'" + str(value).replace("'", "''") + "'"


def write_seed_sql(data):
    lines = [
        "-- ============================================================================",
        "-- 03_seed.sql - Fake seed data",
        "-- Madar Electronics: September-November 2026 (3 full months)",
        "-- \"Last month\" in December 2026 = November 2026",
        "-- Generated by data/generate_seed.py - do not edit by hand",
        "-- Safe to re-run: on conflict (id) do nothing",
        "-- ============================================================================",
        "",
        "begin;",
        "",
    ]

    def insert(table, columns, rows):
        lines.append(f"insert into public.{table} ({', '.join(columns)}) values")
        values = [
            "    (" + ", ".join(sql_escape(row[c]) for c in columns) + ")"
            for row in rows
        ]
        lines.append(",\n".join(values))
        lines.append("on conflict (id) do nothing;")
        lines.append("")

    insert("customers", ["id", "full_name", "city", "email", "phone"], data["customers"])
    insert("products", ["id", "sku", "name", "category", "current_price"], data["products"])
    insert("orders", ["id", "customer_id", "order_date", "status", "channel", "branch"],
           data["orders"])
    insert("order_items",
           ["id", "order_id", "product_id", "quantity", "unit_price",
            "discount_amount", "return_amount"],
           data["order_items"])

    # Reset identity sequences after inserting explicit ids, so new rows
    # added from the UI continue from the right number
    for table in ["customers", "products", "orders", "order_items"]:
        lines.append(
            f"select setval(pg_get_serial_sequence('public.{table}', 'id'),"
            f" (select max(id) from public.{table}));"
        )
    lines += ["", "commit;", ""]

    path = ROOT / "sql" / "03_seed.sql"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def summarize(data):
    orders = data["orders"]
    items = data["order_items"]
    counted = {o["id"] for o in orders if o["status"] != "cancelled"}
    gross = sum(i["quantity"] * i["unit_price"] for i in items if i["order_id"] in counted)
    discounts = sum(i["discount_amount"] for i in items if i["order_id"] in counted)
    returns = sum(i["return_amount"] for i in items if i["order_id"] in counted)
    months = sorted({o["order_day"][:7] for o in orders})
    print(f"customers      : {len(data['customers'])}")
    print(f"products       : {len(data['products'])}")
    print(f"orders         : {len(orders)}  (counted {len(counted)}, "
          f"cancelled {len(orders) - len(counted)} = "
          f"{(len(orders) - len(counted)) / len(orders) * 100:.1f}%)")
    print(f"order_items    : {len(items)}")
    print(f"months         : {', '.join(months)}")
    print(f"channels       : branch={sum(1 for o in orders if o['channel'] == 'branch')}, "
          f"online={sum(1 for o in orders if o['channel'] == 'online')}")
    print(f"branches       : {sorted({o['branch'] for o in orders if o['branch']})}")
    print(f"gross (counted): {gross:,.0f} EGP")
    print(f"discounts      : {discounts:,.0f} EGP")
    print(f"returns        : {returns:,.0f} EGP")
    print(f"net (counted)  : {gross - discounts - returns:,.0f} EGP")
    # Project minimum checks
    assert len(orders) >= 320, "orders below minimum"
    assert len(data["products"]) >= 20
    assert len(data["customers"]) >= 50
    assert len(months) == 3
    print("minimum checks : OK (>=320 orders, >=20 products, >=50 customers, 3 months)")


def main():
    data = build_data()
    sql_path = write_seed_sql(data)
    json_path = ROOT / "data" / "seed_data.json"
    json_path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {sql_path}")
    print(f"wrote {json_path}")
    summarize(data)


if __name__ == "__main__":
    main()
