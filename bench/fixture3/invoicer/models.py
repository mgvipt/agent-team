from dataclasses import dataclass, field


@dataclass
class Item:
    name: str
    qty: int
    price: float
    category: str = "general"

    def line_total(self):
        return round(self.qty * self.price, 2)


@dataclass
class Invoice:
    id: int
    customer: str
    items: list = field(default_factory=list)
    tax_rate: float = 0.2
    discount_pct: float = 0.0
    paid: bool = False

    def to_dict(self):
        return {
            "id": self.id,
            "customer": self.customer,
            "items": [vars(i) for i in self.items],
            "tax_rate": self.tax_rate,
            "discount_pct": self.discount_pct,
            "paid": self.paid,
        }

    @classmethod
    def from_dict(cls, d):
        d = dict(d)
        d["items"] = [Item(**i) for i in d.get("items", [])]
        return cls(**d)
