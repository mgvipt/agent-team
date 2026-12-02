import argparse
import sys

from .storage import Store


def main(argv=None, out=sys.stdout):
    p = argparse.ArgumentParser(prog="todo")
    p.add_argument("--file", default="todo.json")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add"); a.add_argument("title"); a.add_argument("--tag", action="append", default=[])
    d = sub.add_parser("done"); d.add_argument("id", type=int)
    r = sub.add_parser("rm"); r.add_argument("id", type=int)
    sub.add_parser("list")
    x = p.parse_args(argv)
    s = Store(x.file)
    if x.cmd == "add":
        t = s.add(x.title, x.tag)
        print("added %d" % t.id, file=out)
    elif x.cmd == "done":
        s.complete(x.id)
    elif x.cmd == "rm":
        s.remove(x.id)
    else:
        for t in s.load():
            print("[%s] %d %s" % ("x" if t.done else " ", t.id, t.title), file=out)
    return 0
