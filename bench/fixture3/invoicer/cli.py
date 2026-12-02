import argparse
import sys

from .models import Invoice, Item
from .report import csv_export, text_report
from .storage import Store
from .pricing import total


def main(argv=None, out=sys.stdout):
    p = argparse.ArgumentParser(prog="invoicer")
    p.add_argument("--file", default="invoices.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("new")
    a.add_argument("customer")
    a.add_argument("--item", action="append", default=[], help="name:qty:price[:category]")
    a.add_argument("--discount", type=float, default=0.0)
    s = sub.add_parser("show"); s.add_argument("id", type=int)
    sub.add_parser("list")
    sub.add_parser("csv")
    x = p.parse_args(argv)
    st = Store(x.file)
    if x.cmd == "new":
        items = []
        for spec in x.item:
            parts = spec.split(":")
            items.append(Item(parts[0], int(parts[1]), float(parts[2]), *(parts[3:4])))
        inv = st.add(Invoice(id=0, customer=x.customer, items=items, discount_pct=x.discount))
        print("created %d" % inv.id, file=out)
    elif x.cmd == "show":
        print(text_report(st.get(x.id)), file=out)
    elif x.cmd == "list":
        for inv in st.load():
            print("%d %s %.2f%s" % (inv.id, inv.customer, total(inv), " paid" if inv.paid else ""), file=out)
    else:
        out.write(csv_export(st.load()))
    return 0
