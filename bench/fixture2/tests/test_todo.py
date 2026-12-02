import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from todo.cli import main  # noqa: E402
from todo.storage import Store  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = os.path.join(self.tmp.name, "t.json")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        out = io.StringIO()
        code = main(["--file", self.file, *args], out=out)
        return code, out.getvalue()


class Ids(Base):
    def test_unique_after_remove(self):
        s = Store(self.file)
        a, b = s.add("a"), s.add("b")
        s.remove(a.id)
        c = s.add("c")
        self.assertNotIn(c.id, {b.id})
        self.assertEqual(len({t.id for t in s.load()}), 2)

    def test_unique_after_removing_last(self):
        s = Store(self.file)
        s.add("a"); b = s.add("b")
        s.remove(b.id)
        self.assertNotEqual(s.add("c").id, b.id)


class UnknownId(Base):
    def test_done_unknown(self):
        self.run_cli("add", "x")
        self.assertEqual(self.run_cli("done", "99"), (1, "no task 99\n"))

    def test_rm_unknown(self):
        self.assertEqual(self.run_cli("rm", "5"), (1, "no task 5\n"))

    def test_known_ok(self):
        self.run_cli("add", "x")
        self.assertEqual(self.run_cli("done", "1")[0], 0)


class Due(Base):
    def test_add_and_list_due(self):
        self.run_cli("add", "pay rent", "--due", "2026-01-31")
        code, out = self.run_cli("list")
        self.assertEqual(code, 0)
        self.assertIn("pay rent (due 2026-01-31)", out)

    def test_bad_date_rejected(self):
        with self.assertRaises(SystemExit):
            self.run_cli("add", "x", "--due", "31.01.2026")

    def test_old_file_loads(self):
        with open(self.file, "w") as f:
            json.dump([{"id": 1, "title": "old", "done": False, "tags": []}], f)
        self.assertIn("old", self.run_cli("list")[1])

    def test_overdue(self):
        self.run_cli("add", "late", "--due", "2026-01-10")
        self.run_cli("add", "future", "--due", "2026-03-01")
        self.run_cli("add", "nodue")
        self.run_cli("add", "late-done", "--due", "2026-01-05")
        self.run_cli("done", "4")
        out = self.run_cli("list", "--overdue", "--today", "2026-02-01")[1]
        self.assertIn("late", out)
        for word in ("future", "nodue", "late-done"):
            self.assertNotIn(word, out)


class Tags(Base):
    def test_filter(self):
        self.run_cli("add", "a", "--tag", "home")
        self.run_cli("add", "b", "--tag", "work")
        out = self.run_cli("list", "--tag", "work")[1]
        self.assertIn("b", out.split()); self.assertNotIn("a", out.split())


if __name__ == "__main__":
    unittest.main()
