"""Pharmacy OTC Supplier Price Optimiser — CLI entry point.

Usage:
    python main.py                          # uses data/order_list.csv
    python main.py --order my_order.csv
"""
import argparse

from src.loader import load_order, load_price_list, load_suppliers
from src.matcher import match_item
from src.optimiser import baseline_single_supplier, optimise
from src.report import export_csv, print_report


def main() -> None:
    parser = argparse.ArgumentParser(description="Find the cheapest way to split an OTC order across suppliers.")
    parser.add_argument("--order", default="data/order_list.csv", help="CSV of items to order")
    parser.add_argument("--suppliers", default="data/suppliers.json", help="Supplier terms config")
    parser.add_argument("--out", default="output", help="Directory for CSV exports")
    args = parser.parse_args()

    suppliers = load_suppliers(args.suppliers)
    print(f"Loaded {len(suppliers)} suppliers.")

    catalogue = []
    for s in suppliers:
        catalogue.extend(load_price_list(s))
    print(f"Loaded {len(catalogue)} price-list lines.")

    order = load_order(args.order)
    print(f"Order contains {len(order)} items. Matching across suppliers...")

    quotes_by_item = {item.canonical: match_item(item, catalogue) for item in order}

    baskets, unmatched = optimise(quotes_by_item, suppliers)
    baseline = baseline_single_supplier(quotes_by_item, suppliers)

    print_report(baskets, unmatched, baseline)

    paths = export_csv(baskets, args.out)
    print("\nExported for Power BI:")
    for p in paths:
        print(f"  {p}")


if __name__ == "__main__":
    main()
