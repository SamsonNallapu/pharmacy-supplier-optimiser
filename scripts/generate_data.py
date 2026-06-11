"""Generate realistic sample data: 9 supplier price lists + a weekly order list.

Each supplier names the same products slightly differently (just like real
wholesalers do), prices vary by a few percent, and not every supplier stocks
every line. Run from the project root:

    python scripts/generate_data.py
"""
import csv
import json
import random
from pathlib import Path

random.seed(42)

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
SUPPLIER_DIR = DATA_DIR / "suppliers"

# Canonical OTC product list: (name, strength, pack_size, typical pack price GBP)
PRODUCTS = [
    ("Paracetamol Tablets", "500mg", 16, 0.55),
    ("Paracetamol Tablets", "500mg", 32, 0.95),
    ("Ibuprofen Tablets", "200mg", 16, 0.65),
    ("Ibuprofen Tablets", "400mg", 24, 1.40),
    ("Aspirin Dispersible Tablets", "300mg", 32, 1.10),
    ("Cetirizine Tablets", "10mg", 30, 1.75),
    ("Loratadine Tablets", "10mg", 30, 1.80),
    ("Chlorphenamine Tablets", "4mg", 28, 2.10),
    ("Omeprazole Capsules", "20mg", 14, 2.95),
    ("Gaviscon Liquid Peppermint", "", 300, 5.20),
    ("Senna Tablets", "7.5mg", 60, 2.40),
    ("Loperamide Capsules", "2mg", 30, 2.85),
    ("Simple Linctus", "", 200, 1.95),
    ("Throat Lozenges Honey & Lemon", "", 24, 1.60),
    ("Vitamin D3 Tablets", "1000iu", 90, 3.10),
    ("Vitamin C Tablets", "1000mg", 60, 2.60),
    ("Folic Acid Tablets", "400mcg", 90, 1.85),
    ("Hydrocortisone Cream", "1%", 15, 2.30),
    ("E45 Cream", "", 125, 4.10),
    ("Antiseptic Cream", "", 30, 1.70),
    ("Sterile Plasters Assorted", "", 40, 1.25),
    ("Nicotine Gum Mint", "2mg", 96, 9.80),
    ("Saline Nasal Spray", "", 100, 2.75),
    ("Eye Drops Dry Eye Relief", "", 10, 3.40),
    ("Glucose Tablets Orange", "", 12, 0.90),
]

SUPPLIERS = [
    {"name": "AAH Wholesale",      "delivery_fee": 4.95, "free_delivery_over": 75.0,  "min_order_value": 25.0},
    {"name": "Alliance Direct",    "delivery_fee": 5.50, "free_delivery_over": 100.0, "min_order_value": 30.0},
    {"name": "Phoenix Supplies",   "delivery_fee": 3.95, "free_delivery_over": 60.0,  "min_order_value": 20.0},
    {"name": "Medico Trading",     "delivery_fee": 6.00, "free_delivery_over": 120.0, "min_order_value": 40.0},
    {"name": "Bestway Pharma",     "delivery_fee": 4.50, "free_delivery_over": 80.0,  "min_order_value": 25.0},
    {"name": "Sigma Healthcare",   "delivery_fee": 5.00, "free_delivery_over": 90.0,  "min_order_value": 35.0},
    {"name": "DE Pharma Direct",   "delivery_fee": 3.50, "free_delivery_over": 50.0,  "min_order_value": 15.0},
    {"name": "Lexon Wholesale",    "delivery_fee": 4.25, "free_delivery_over": 70.0,  "min_order_value": 20.0},
    {"name": "Trident Pharm",      "delivery_fee": 5.95, "free_delivery_over": 110.0, "min_order_value": 30.0},
]

# Different suppliers format the same product name differently
def style_name(name: str, strength: str, pack: int, style: int) -> str:
    base = name
    if style == 0:
        return f"{base} {strength} x{pack}".replace("  ", " ").strip()
    if style == 1:
        return f"{base.upper()} {strength.upper()} - {pack} PACK".replace("  ", " ").strip()
    if style == 2:
        s = f" {strength}" if strength else ""
        return f"{base}{s} ({pack})"
    if style == 3:
        short = base.replace("Tablets", "Tabs").replace("Capsules", "Caps")
        return f"{short} {strength} {pack}s".replace("  ", " ").strip()
    s = f" {strength}" if strength else ""
    return f"{base.lower()}{s} pk{pack}"


def main() -> None:
    SUPPLIER_DIR.mkdir(parents=True, exist_ok=True)

    # suppliers.json — terms for each wholesaler
    config = []
    for s in SUPPLIERS:
        fname = s["name"].lower().replace(" ", "_") + ".csv"
        config.append({**s, "price_list": f"data/suppliers/{fname}"})
    (DATA_DIR / "suppliers.json").write_text(json.dumps(config, indent=2))

    # Price lists: each supplier stocks ~85% of lines, prices vary ±12%
    for i, s in enumerate(config):
        rows = []
        for name, strength, pack, base_price in PRODUCTS:
            if random.random() < 0.15:        # supplier doesn't stock this line
                continue
            price = round(base_price * random.uniform(0.88, 1.12), 2)
            rows.append({
                "product_description": style_name(name, strength, pack, (i + hash(name)) % 5),
                "pack_price_gbp": f"{price:.2f}",
            })
        random.shuffle(rows)
        with open(DATA_DIR.parent / s["price_list"], "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=["product_description", "pack_price_gbp"])
            writer.writeheader()
            writer.writerows(rows)

    # Weekly order list — what the pharmacy wants to buy (canonical names)
    with open(DATA_DIR / "order_list.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["product_name", "strength", "pack_size", "quantity"])
        writer.writeheader()
        for name, strength, pack, _ in PRODUCTS:
            writer.writerow({
                "product_name": name,
                "strength": strength,
                "pack_size": pack,
                "quantity": random.randint(2, 12),
            })

    print(f"Generated {len(config)} supplier price lists and order_list.csv in {DATA_DIR}")


if __name__ == "__main__":
    main()
