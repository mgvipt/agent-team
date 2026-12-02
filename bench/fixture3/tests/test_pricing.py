import unittest
from decimal import Decimal

import _base  # noqa: F401
from invoicer.models import Invoice, Item
from invoicer import pricing


def sample(pct=0):
    return Invoice(id=1, customer="acme",
                   items=[Item("Widget", 3, Decimal("19.99")), Item("Book", 2, Decimal("12.50"), "books")],
                   tax_rates={"books": Decimal("0.05")}, discount_pct=Decimal(pct))


class Pricing(unittest.TestCase):
    def test_types_are_decimal(self):
        inv = sample()
        for v in (pricing.subtotal(inv), pricing.tax(inv), pricing.total(inv), inv.items[0].line_total()):
            self.assertIsInstance(v, Decimal)

    def test_subtotal(self):
        self.assertEqual(pricing.subtotal(sample()), Decimal("84.97"))

    def test_per_category_tax_no_discount(self):
        # 59.97 * 0.20 = 11.994 -> 11.99 ; 25.00 * 0.05 = 1.25
        self.assertEqual(pricing.tax(sample()), Decimal("13.24"))
        self.assertEqual(pricing.total(sample()), Decimal("98.21"))

    def test_discount_before_tax(self):
        inv = sample(10)
        self.assertEqual(pricing.discount(inv), Decimal("8.50"))
        # 53.973 * 0.2 = 10.7946 -> 10.79 ; 22.5 * 0.05 = 1.125 -> 1.13
        self.assertEqual(pricing.tax(inv), Decimal("11.92"))
        self.assertEqual(pricing.total(inv), Decimal("88.39"))

    def test_default_rate(self):
        inv = Invoice(id=1, customer="x", items=[Item("a", 1, Decimal("10"))])
        self.assertEqual(inv.tax_rate, Decimal("0.20"))
        self.assertEqual(pricing.total(inv), Decimal("12.00"))

    def test_float_price_is_converted(self):
        inv = Invoice(id=1, customer="x", items=[Item("a", 3, 0.1)])
        self.assertEqual(pricing.subtotal(inv), Decimal("0.30"))

    def test_empty(self):
        inv = Invoice(id=1, customer="x")
        self.assertEqual(pricing.total(inv), Decimal("0.00"))


if __name__ == "__main__":
    unittest.main()
