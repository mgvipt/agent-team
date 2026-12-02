import json
import unittest
from decimal import Decimal

from _base import Base
from invoicer.models import Invoice, Item
from invoicer.storage import Store


class Storage(Base):
    def test_v2_format_and_money_as_strings(self):
        s = Store(self.file)
        s.add(Invoice(id=0, customer="acme", items=[Item("a", 1, Decimal("1.10"))]))
        with open(self.file, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["version"], 2)
        self.assertEqual(data["next_id"], 2)
        self.assertEqual(data["invoices"][0]["items"][0]["price"], "1.10")

    def test_round_trip_keeps_decimals_and_rates(self):
        s = Store(self.file)
        inv = s.add(Invoice(id=0, customer="acme", items=[Item("b", 2, Decimal("12.50"), "books")],
                            tax_rates={"books": Decimal("0.05")}, due="2026-03-01"))
        got = s.get(inv.id)
        self.assertEqual(got.items[0].price, Decimal("12.50"))
        self.assertEqual(got.tax_rates["books"], Decimal("0.05"))
        self.assertEqual(got.due, "2026-03-01")

    def test_loads_v1_file(self):
        with open(self.file, "w", encoding="utf-8") as f:
            json.dump([{"id": 1, "customer": "old", "items": [{"name": "a", "qty": 3, "price": 0.1}],
                        "tax_rate": 0.2, "discount_pct": 0.0, "paid": False},
                       {"id": 4, "customer": "old2", "items": [], "tax_rate": 0.2,
                        "discount_pct": 0.0, "paid": True}], f)
        s = Store(self.file)
        invs = s.load()
        self.assertEqual(invs[0].items[0].price, Decimal("0.10"))
        self.assertIsNone(invs[0].due)
        self.assertEqual(s.add(Invoice(id=0, customer="new")).id, 5)

    def test_ids_unique_after_removing_last(self):
        s = Store(self.file)
        s.add(Invoice(id=0, customer="a"))
        b = s.add(Invoice(id=0, customer="b"))
        s.remove(b.id)
        self.assertNotEqual(s.add(Invoice(id=0, customer="c")).id, b.id)

    def test_missing_file(self):
        self.assertEqual(Store(self.file).load(), [])


if __name__ == "__main__":
    unittest.main()
