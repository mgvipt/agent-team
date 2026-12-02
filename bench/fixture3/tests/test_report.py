import csv
import io
import unittest
from decimal import Decimal

import _base  # noqa: F401
from invoicer.models import Invoice, Item
from invoicer.report import csv_export, text_report


class Report(unittest.TestCase):
    def test_text_report(self):
        inv = Invoice(id=7, customer="acme",
                      items=[Item("Widget", 3, Decimal("19.99")), Item("Book", 2, Decimal("12.50"), "books")],
                      tax_rates={"books": Decimal("0.05")}, discount_pct=Decimal("10"))
        self.assertEqual(text_report(inv).splitlines(), [
            "Invoice 7 for acme",
            "  Widget x3  59.97",
            "  Book x2  25.00",
            "Subtotal: 84.97",
            "Discount: 8.50",
            "Tax: 11.92",
            "Total: 88.39",
        ])

    def test_no_discount_line_without_discount(self):
        inv = Invoice(id=1, customer="x", items=[Item("a", 1, Decimal("10"))])
        self.assertNotIn("Discount", text_report(inv))

    def test_csv_escapes(self):
        inv = Invoice(id=1, customer='Smith, "Bob"', items=[Item('Bolt, 5mm "zinc"', 10, Decimal("0.5"), "hw")])
        text = csv_export([inv])
        rows = list(csv.reader(io.StringIO(text)))
        self.assertEqual(rows[0], ["id", "customer", "item", "qty", "price", "category"])
        self.assertEqual(rows[1], ["1", 'Smith, "Bob"', 'Bolt, 5mm "zinc"', "10", "0.50", "hw"])
        self.assertTrue(text.endswith("\n") and "\r" not in text)


if __name__ == "__main__":
    unittest.main()
