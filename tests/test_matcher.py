"""Tests for fuzzy matching and its safety guards."""
from src.matcher import extract_pack_size, extract_strength, match_item, normalise
from src.models import OrderItem, SupplierProduct


def make_item(**kwargs):
    defaults = dict(product_name="Paracetamol Tablets", strength="500mg", pack_size=16, quantity=5)
    defaults.update(kwargs)
    return OrderItem(**defaults)


def test_normalise_expands_abbreviations():
    assert normalise("Paracetamol Tabs 500mg") == "paracetamol tablets 500mg"
    assert normalise("Omeprazole CAPS 20MG") == "omeprazole capsules 20mg"


def test_extract_strength():
    assert extract_strength("Ibuprofen 400mg x24") == "400mg"
    assert extract_strength("Vitamin D3 1000iu (90)") == "1000iu"
    assert extract_strength("Hydrocortisone Cream 1% 15g") == "1%"
    assert extract_strength("E45 Cream") is None


def test_extract_pack_size_formats():
    assert extract_pack_size("Paracetamol 500mg x16") == 16
    assert extract_pack_size("PARACETAMOL 500MG - 32 PACK") == 32
    assert extract_pack_size("Senna 7.5mg (60)") == 60
    assert extract_pack_size("Ibuprofen Tabs 200mg 16s") == 16
    assert extract_pack_size("glucose tablets pk12") == 12


def test_matches_differently_formatted_names():
    item = make_item()
    catalogue = [
        SupplierProduct("Supplier A", "PARACETAMOL TABLETS 500MG - 16 PACK", 0.52),
        SupplierProduct("Supplier B", "Paracetamol Tabs 500mg 16s", 0.49),
    ]
    quotes = match_item(item, catalogue)
    assert {q.supplier for q in quotes} == {"Supplier A", "Supplier B"}
    assert quotes[0].supplier == "Supplier B"  # sorted cheapest first


def test_rejects_wrong_strength():
    item = make_item(product_name="Ibuprofen Tablets", strength="200mg")
    catalogue = [SupplierProduct("Supplier A", "Ibuprofen Tablets 400mg x16", 0.60)]
    assert match_item(item, catalogue) == []


def test_rejects_wrong_pack_size():
    item = make_item(pack_size=16)
    catalogue = [SupplierProduct("Supplier A", "Paracetamol Tablets 500mg x32", 0.90)]
    assert match_item(item, catalogue) == []


def test_keeps_best_offer_per_supplier():
    item = make_item()
    catalogue = [
        SupplierProduct("Supplier A", "Paracetamol Tablets 500mg x16", 0.55),
        SupplierProduct("Supplier A", "Paracetamol Tabs 500mg 16s", 0.50),
    ]
    quotes = match_item(item, catalogue)
    assert len(quotes) == 1
