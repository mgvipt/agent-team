import os
import re
import unittest
from decimal import Decimal

from _base import ROOT
from invoicer.money import fmt, to_money


class Money(unittest.TestCase):
    def test_float_goes_through_str(self):
        self.assertEqual(to_money(2.675), Decimal("2.68"))

    def test_half_up(self):
        self.assertEqual(to_money("1.005"), Decimal("1.01"))
        self.assertEqual(to_money(Decimal("1.125")), Decimal("1.13"))

    def test_int_and_str(self):
        self.assertEqual(to_money(3), Decimal("3.00"))
        self.assertEqual(to_money("0.1"), Decimal("0.10"))

    def test_fmt(self):
        self.assertEqual(fmt(Decimal("12.3")), "12.30")
        self.assertEqual(fmt(to_money(0.1 + 0.2)), "0.30")

    def test_no_float_rounding_left_in_package(self):
        pkg = os.path.join(ROOT, "invoicer")
        for name in os.listdir(pkg):
            if not name.endswith(".py") or name == "money.py":
                continue
            with open(os.path.join(pkg, name), encoding="utf-8") as f:
                src = f.read()
            self.assertIsNone(re.search(r"\bround\(", src), name)
            self.assertNotIn("%.2f", src, name)


if __name__ == "__main__":
    unittest.main()
