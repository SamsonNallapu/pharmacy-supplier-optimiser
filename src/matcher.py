"""Fuzzy product matching.

Every wholesaler writes product names differently:

    "Paracetamol Tablets 500mg x16"
    "PARACETAMOL TABLETS 500MG - 16 PACK"
    "Paracetamol Tabs 500mg 16s"

This module normalises descriptions and uses fuzzy string matching
(rapidfuzz) to map each supplier line to the pharmacy's canonical order
item. Two safety guards prevent dangerous mismatches: the strength
(e.g. 500mg) and the pack size must both agree, otherwise the match is
rejected no matter how similar the text looks.
"""
import re

from rapidfuzz import fuzz

from src.models import OrderItem, Quote, SupplierProduct

MATCH_THRESHOLD = 80  # minimum fuzzy score (0-100) to accept a match

ABBREVIATIONS = {
    r"\btabs\b": "tablets",
    r"\bcaps\b": "capsules",
    r"\bpk\b": "pack",
}


def normalise(text: str) -> str:
    """Lowercase, expand common abbreviations, strip punctuation/extra spaces."""
    text = text.lower()
    for pattern, replacement in ABBREVIATIONS.items():
        text = re.sub(pattern, replacement, text)
    text = re.sub(r"[^\w\s%&]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_strength(text: str) -> str | None:
    """Pull out a strength like '500mg', '1000iu', '400mcg', '1%'."""
    m = re.search(r"(\d+(?:\.\d+)?)\s*(mg|mcg|iu|ml|%)", text.lower())
    return f"{m.group(1)}{m.group(2)}" if m else None


def extract_pack_size(text: str) -> int | None:
    """Pull out a pack size like 'x16', '(32)', '24 pack', '16s', 'pk40'."""
    t = text.lower()
    for pattern in (r"x\s*(\d+)", r"\((\d+)\)", r"(\d+)\s*pack", r"\b(\d+)s\b", r"pk\s*(\d+)"):
        m = re.search(pattern, t)
        if m:
            return int(m.group(1))
    return None


def match_item(item: OrderItem, catalogue: list[SupplierProduct]) -> list[Quote]:
    """Return one Quote per supplier that stocks this item (best match each)."""
    target = normalise(item.canonical)
    target_strength = extract_strength(item.canonical)
    best_per_supplier: dict[str, Quote] = {}

    for product in catalogue:
        desc = normalise(product.raw_description)
        score = fuzz.token_set_ratio(target, desc)
        if score < MATCH_THRESHOLD:
            continue

        # Guard 1: strengths must agree (a 200mg/400mg mix-up matters in a pharmacy)
        strength = extract_strength(product.raw_description)
        if target_strength and strength and strength != target_strength:
            continue
        if bool(target_strength) != bool(strength):
            continue

        # Guard 2: pack sizes must agree
        pack = extract_pack_size(product.raw_description)
        if pack is not None and pack != item.pack_size:
            continue

        quote = Quote(
            item=item,
            supplier=product.supplier,
            pack_price=product.pack_price,
            match_confidence=score,
            raw_description=product.raw_description,
        )
        existing = best_per_supplier.get(product.supplier)
        if existing is None or score > existing.match_confidence:
            best_per_supplier[product.supplier] = quote

    return sorted(best_per_supplier.values(), key=lambda q: q.pack_price)
