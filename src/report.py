"""Console report + CSV exports (designed to load straight into Power BI)."""
import csv
from datetime import date
from pathlib import Path

from src.models import Basket
from src.optimiser import total_cost


def print_report(
    baskets: dict[str, Basket],
    unmatched: list[str],
    baseline: tuple[str, float] | None,
) -> None:
    print("\n" + "=" * 64)
    print("RECOMMENDED ORDER".center(64))
    print("=" * 64)

    for name in sorted(baskets):
        b = baskets[name]
        print(f"\n--- {name} ---")
        for q in sorted(b.quotes, key=lambda q: q.item.canonical):
            print(f"  {q.item.canonical:<42} x{q.item.quantity:<3} "
                  f"@ £{q.pack_price:>5.2f} = £{q.line_total:>7.2f}")
        delivery_note = "FREE" if b.delivery == 0 else f"£{b.delivery:.2f}"
        print(f"  {'Goods':<54} £{b.goods_total:>7.2f}")
        print(f"  {'Delivery':<54} {delivery_note:>8}")
        print(f"  {'Basket total':<54} £{b.total:>7.2f}")

    optimised = total_cost(baskets)
    print("\n" + "-" * 64)
    print(f"  {'TOTAL (optimised, ' + str(len(baskets)) + ' suppliers)':<54} £{optimised:>7.2f}")

    if baseline:
        name, cost = baseline
        saving = round(cost - optimised, 2)
        pct = (saving / cost * 100) if cost else 0
        print(f"  {'Baseline (everything via ' + name + ')':<54} £{cost:>7.2f}")
        print(f"  {'SAVING THIS ORDER':<54} £{saving:>7.2f}  ({pct:.1f}%)")
    print("-" * 64)

    if unmatched:
        print("\nNo supplier matched these items (check names / stock):")
        for key in unmatched:
            print(f"  - {key}")


def export_csv(baskets: dict[str, Basket], out_dir: str | Path = "output") -> list[Path]:
    """Write recommended_order.csv + order_summary.csv for Power BI."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    today = date.today().isoformat()

    order_path = out / "recommended_order.csv"
    with open(order_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_date", "supplier", "product", "supplier_description",
                    "quantity", "pack_price_gbp", "line_total_gbp", "match_confidence"])
        for b in baskets.values():
            for q in b.quotes:
                w.writerow([today, q.supplier, q.item.canonical, q.raw_description,
                            q.item.quantity, f"{q.pack_price:.2f}",
                            f"{q.line_total:.2f}", f"{q.match_confidence:.0f}"])

    summary_path = out / "order_summary.csv"
    with open(summary_path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["order_date", "supplier", "lines", "goods_gbp", "delivery_gbp", "total_gbp"])
        for name, b in sorted(baskets.items()):
            w.writerow([today, name, len(b.quotes), f"{b.goods_total:.2f}",
                        f"{b.delivery:.2f}", f"{b.total:.2f}"])

    return [order_path, summary_path]
