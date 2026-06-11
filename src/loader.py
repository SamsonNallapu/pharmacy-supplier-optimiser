"""Load supplier terms (suppliers.json) and their CSV price lists."""
import csv
import json
from pathlib import Path

from src.models import OrderItem, Supplier, SupplierProduct


def load_suppliers(config_path: str | Path) -> list[Supplier]:
    config_path = Path(config_path)
    data = json.loads(config_path.read_text())
    return [Supplier(**entry) for entry in data]


def load_price_list(supplier: Supplier, base_dir: str | Path = ".") -> list[SupplierProduct]:
    path = Path(base_dir) / supplier.price_list
    products = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            try:
                price = float(row["pack_price_gbp"])
            except (KeyError, ValueError):
                continue  # skip malformed rows rather than crash
            if price <= 0:
                continue
            products.append(SupplierProduct(
                supplier=supplier.name,
                raw_description=row["product_description"].strip(),
                pack_price=price,
            ))
    return products


def load_order(path: str | Path) -> list[OrderItem]:
    items = []
    with open(path, newline="") as f:
        for row in csv.DictReader(f):
            items.append(OrderItem(
                product_name=row["product_name"].strip(),
                strength=row["strength"].strip(),
                pack_size=int(row["pack_size"]),
                quantity=int(row["quantity"]),
            ))
    return items
