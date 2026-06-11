"""Core data models."""
from dataclasses import dataclass, field


@dataclass
class Supplier:
    """A wholesaler and their commercial terms."""
    name: str
    delivery_fee: float
    free_delivery_over: float
    min_order_value: float
    price_list: str


@dataclass
class SupplierProduct:
    """One line on a supplier's price list."""
    supplier: str
    raw_description: str
    pack_price: float


@dataclass
class OrderItem:
    """One line the pharmacy wants to order."""
    product_name: str
    strength: str
    pack_size: int
    quantity: int

    @property
    def canonical(self) -> str:
        return f"{self.product_name} {self.strength} x{self.pack_size}".replace("  ", " ").strip()


@dataclass
class Quote:
    """A matched supplier offer for an order item."""
    item: OrderItem
    supplier: str
    pack_price: float
    match_confidence: float
    raw_description: str

    @property
    def line_total(self) -> float:
        return round(self.pack_price * self.item.quantity, 2)


@dataclass
class Basket:
    """All lines assigned to one supplier, plus delivery cost logic."""
    supplier: Supplier
    quotes: list = field(default_factory=list)

    @property
    def goods_total(self) -> float:
        return round(sum(q.line_total for q in self.quotes), 2)

    @property
    def delivery(self) -> float:
        if not self.quotes:
            return 0.0
        return 0.0 if self.goods_total >= self.supplier.free_delivery_over else self.supplier.delivery_fee

    @property
    def total(self) -> float:
        return round(self.goods_total + self.delivery, 2)

    @property
    def meets_minimum(self) -> bool:
        return not self.quotes or self.goods_total >= self.supplier.min_order_value
