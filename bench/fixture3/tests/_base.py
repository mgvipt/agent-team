import io
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.file = os.path.join(self.tmp.name, "inv.json")

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *args):
        from invoicer.cli import main
        out = io.StringIO()
        code = main(["--file", self.file, *args], out=out)
        return code, out.getvalue()
