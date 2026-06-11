"""Tests for the optimiser: greedy pass + delivery/minimum consolidation."""
from src.models import OrderItem, Quote, Supplier
from src.optimiser import baseline_single_supplier, optimise, total_cost


def make_suppliers():
    return [
        Supplier("Cheap Co", delivery_fee=5.0, free_delivery_over=100.0, min_order_value=10.0, price_list=""),
        Supplier("Steady Co", delivery_fee=4.0, free_delivery_over=20.0, min_order_value=5.0, price_list=""),
    ]


def quote(item, supplier, price):
    return Quote(item=item, supplier=supplier, pack_price=price, match_confidence=95.0, raw_description="")


def test_greedy_picks_cheapest_when_no_fees_bite():
    item = OrderItem("Paracetamol Tablets", "500mg", 16, quantity=100)
    suppliers = make_suppliers()
    quotes = {item.canonical: [quote(item, "Cheap Co", 1.00), quote(item, "Steady Co", 1.10)]}
    baskets, unmatched = optimise(quotes, suppliers)
    assert unmatched == []
    assert list(baskets) == ["Cheap Co"]
    assert baskets["Cheap Co"].delivery == 0.0  # £100 goods hits free delivery


def test_consolidates_to_avoid_delivery_fee():
    # Item A is 5p cheaper at Cheap Co, but splitting means paying Cheap Co's
    # £5 delivery. Cheaper overall to put everything with Steady Co.
    a = OrderItem("Ibuprofen Tablets", "200mg", 16, quantity=1)
    b = OrderItem("Cetirizine Tablets", "10mg", 30, quantity=10)
    suppliers = make_suppliers()
    quotes = {
        a.canonical: [quote(a, "Cheap Co", 1.00), quote(a, "Steady Co", 1.05)],
        b.canonical: [quote(b, "Steady Co", 3.00)],
    }
    baskets, _ = optimise(quotes, suppliers)
    assert list(baskets) == ["Steady Co"]


def test_moves_basket_below_minimum_order_value():
    a = OrderItem("Senna Tablets", "7.5mg", 60, quantity=1)  # £2 < Cheap Co £10 minimum
    b = OrderItem("Vitamin C Tablets", "1000mg", 60, quantity=10)
    suppliers = make_suppliers()
    quotes = {
        a.canonical: [quote(a, "Cheap Co", 2.00), quote(a, "Steady Co", 2.40)],
        b.canonical: [quote(b, "Steady Co", 2.60)],
    }
    baskets, _ = optimise(quotes, suppliers)
    assert "Cheap Co" not in baskets
    assert baskets["Steady Co"].meets_minimum


def test_unmatched_items_reported():
    item = OrderItem("Unicorn Dust", "", 1, quantity=1)
    baskets, unmatched = optimise({item.canonical: []}, make_suppliers())
    assert unmatched == [item.canonical]
    assert baskets == {}


def test_baseline_costs_more_or_equal():
    a = OrderItem("Loratadine Tablets", "10mg", 30, quantity=4)
    b = OrderItem("Folic Acid Tablets", "400mcg", 90, quantity=4)
    suppliers = make_suppliers()
    quotes = {
        a.canonical: [quote(a, "Cheap Co", 1.50), quote(a, "Steady Co", 1.90)],
        b.canonical: [quote(b, "Cheap Co", 1.60), quote(b, "Steady Co", 2.00)],
    }
    baskets, _ = optimise(quotes, suppliers)
    baseline = baseline_single_supplier(quotes, suppliers)
    assert baseline is not None
    assert total_cost(baskets) <= baseline[1]
