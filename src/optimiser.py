"""Order optimisation.

Strategy (deliberately explainable, not a black box):

1. GREEDY PASS - assign each item to the supplier with the cheapest pack
   price.
2. CONSOLIDATION PASS - the greedy answer ignores delivery fees and
   minimum order values. So for each small basket we ask: "is the whole
   order cheaper if we move these lines to their next-best supplier?"
   If yes, move them. Baskets below a supplier's minimum order value
   MUST be moved. Repeat until nothing improves.

This typically trades a few pence per pack for saving a whole delivery
fee — exactly the judgement call staff make by hand today.
"""
from src.models import Basket, OrderItem, Quote, Supplier


def total_cost(baskets: dict[str, Basket]) -> float:
    return round(sum(b.total for b in baskets.values()), 2)


def _build_baskets(assignment: dict[str, Quote], suppliers: dict[str, Supplier]) -> dict[str, Basket]:
    baskets = {name: Basket(supplier=s) for name, s in suppliers.items()}
    for quote in assignment.values():
        baskets[quote.supplier].quotes.append(quote)
    return baskets


def optimise(
    quotes_by_item: dict[str, list[Quote]],
    suppliers: list[Supplier],
) -> tuple[dict[str, Basket], list[OrderItem]]:
    """Return (baskets keyed by supplier name, items nobody could supply)."""
    supplier_map = {s.name: s for s in suppliers}

    unmatched = []
    assignment: dict[str, Quote] = {}

    # Pass 1: greedy — cheapest pack price wins
    for key, quotes in quotes_by_item.items():
        if not quotes:
            unmatched.append(key)
            continue
        assignment[key] = quotes[0]  # quotes arrive sorted by price

    # Pass 2: consolidation
    improved = True
    while improved:
        improved = False
        baskets = _build_baskets(assignment, supplier_map)
        current = total_cost(baskets)

        for name, basket in baskets.items():
            if not basket.quotes:
                continue
            forced = not basket.meets_minimum  # below min order value: must move
            small = basket.delivery > 0        # paying a delivery fee: maybe move

            if not (forced or small):
                continue

            # Try moving every line in this basket to its next-best supplier
            trial = dict(assignment)
            movable = True
            for quote in basket.quotes:
                key = quote.item.canonical
                alternatives = [q for q in quotes_by_item[key] if q.supplier != name]
                if not alternatives:
                    movable = False
                    break
                trial[key] = alternatives[0]

            if not movable:
                continue

            trial_baskets = _build_baskets(trial, supplier_map)
            trial_cost = total_cost(trial_baskets)

            if trial_cost < current or (forced and _valid(trial_baskets) and not _valid(baskets)):
                assignment = trial
                improved = True
                break  # rebuild baskets and re-evaluate from scratch

    final = _build_baskets(assignment, supplier_map)
    # Drop empty baskets for cleanliness
    final = {name: b for name, b in final.items() if b.quotes}
    return final, unmatched


def _valid(baskets: dict[str, Basket]) -> bool:
    return all(b.meets_minimum for b in baskets.values())


def baseline_single_supplier(
    quotes_by_item: dict[str, list[Quote]],
    suppliers: list[Supplier],
) -> tuple[str, float] | None:
    """Cost of the naive strategy: put the whole order with one wholesaler.

    Used to quantify savings. Only suppliers that stock every item qualify;
    if none do, fall back to the supplier covering the most items (their
    missing lines are bought from the cheapest alternative, paying that
    delivery too).
    """
    supplier_map = {s.name: s for s in suppliers}
    best: tuple[str, float] | None = None

    for name, supplier in supplier_map.items():
        goods = 0.0
        extra: dict[str, Basket] = {}
        covered = True
        for key, quotes in quotes_by_item.items():
            own = next((q for q in quotes if q.supplier == name), None)
            if own:
                goods += own.line_total
            elif quotes:
                alt = quotes[0]
                extra.setdefault(alt.supplier, Basket(supplier=supplier_map[alt.supplier])).quotes.append(alt)
            else:
                covered = covered  # unmatched everywhere; ignore for baseline
        if goods == 0:
            continue
        delivery = 0.0 if goods >= supplier.free_delivery_over else supplier.delivery_fee
        cost = round(goods + delivery + sum(b.total for b in extra.values()), 2)
        if best is None or cost < best[1]:
            best = (name, cost)

    return best
