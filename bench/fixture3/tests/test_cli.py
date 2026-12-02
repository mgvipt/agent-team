import json
import unittest

from _base import Base


class Cli(Base):
    def test_new_and_show(self):
        code, out = self.run_cli("new", "acme", "--item", "Widget:3:19.99", "--item", "Book:2:12.50:books")
        self.assertEqual((code, out.strip()), (0, "created 1"))
        code, out = self.run_cli("show", "1")
        self.assertIn("Subtotal: 84.97", out)

    def test_unknown_id(self):
        self.assertEqual(self.run_cli("show", "9"), (1, "no invoice 9\n"))
        self.assertEqual(self.run_cli("pay", "9"), (1, "no invoice 9\n"))

    def test_pay_and_list(self):
        self.run_cli("new", "acme", "--item", "a:1:10")
        self.assertEqual(self.run_cli("pay", "1")[0], 0)
        self.assertEqual(self.run_cli("list")[1], "1 acme 12.00 paid\n")

    def test_coupon(self):
        self.run_cli("new", "acme", "--item", "a:1:100", "--coupon", "WELCOME10")
        # 100 - 10 = 90, tax 18 -> 108
        self.assertEqual(self.run_cli("list")[1], "1 acme 108.00\n")

    def test_unknown_coupon_saves_nothing(self):
        self.assertEqual(self.run_cli("new", "acme", "--item", "a:1:1", "--coupon", "NOPE"),
                         (1, "unknown coupon NOPE\n"))
        self.assertEqual(self.run_cli("list")[1], "")

    def test_due_and_overdue(self):
        self.run_cli("new", "a", "--item", "x:1:1", "--due", "2026-01-10")
        self.run_cli("new", "b", "--item", "x:1:1", "--due", "2026-03-10")
        self.run_cli("new", "c", "--item", "x:1:1")
        self.run_cli("new", "d", "--item", "x:1:1", "--due", "2026-01-05")
        self.run_cli("pay", "4")
        code, out = self.run_cli("list", "--overdue", "--today", "2026-02-01")
        self.assertEqual(out, "1 a 1.20\n")
        with open(self.file, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data["invoices"][0]["due"], "2026-01-10")

    def test_bad_due_date(self):
        with self.assertRaises(SystemExit) as cm:
            self.run_cli("new", "a", "--due", "10.01.2026")
        self.assertEqual(cm.exception.code, 2)

    def test_summary_by_customer(self):
        self.run_cli("new", "beta", "--item", "x:1:10")
        self.run_cli("new", "alpha", "--item", "x:1:5")
        self.run_cli("new", "alpha", "--item", "x:1:5")
        self.run_cli("new", "zed", "--item", "x:1:1")
        self.assertEqual(self.run_cli("summary", "--by-customer")[1],
                         "alpha 12.00\nbeta 12.00\nzed 1.20\n")

    def test_csv_command(self):
        self.run_cli("new", "acme", "--item", "a,b:1:2")
        self.assertIn('"a,b"', self.run_cli("csv")[1])


if __name__ == "__main__":
    unittest.main()
