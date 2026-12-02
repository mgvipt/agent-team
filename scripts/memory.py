#!/usr/bin/env python3
"""agent-team shared memory: plain Markdown files any agent can read with Read/Grep.

Layout ($AGENT_TEAM_DIR, default ./.team):
    memory/board.md       who does what right now (one line per assignment / status)
    memory/decisions.md   decisions and the reason behind them
    memory/facts.md       verified facts about the code base, with file:line
    handoffs/<slug>.md    short result of one agent run (<= 15 lines)

Usage:
    memory.py add <board|decisions|facts> <author> <text...>
    memory.py handoff <slug> <author> < text-from-stdin
    memory.py show [board|decisions|facts] [--tail N]
    memory.py search <term>
    memory.py init

Writes are serialised with an atomic mkdir lock, so parallel agents do not
interleave lines. Nothing leaves the machine.
"""
import argparse
import os
import sys
import time

FILES = ("board", "decisions", "facts")
HEADERS = {
    "board": "# Board\n\nOne line per assignment: `time | author | agent -> task | status`.\n\n",
    "decisions": "# Decisions\n\nWhat was decided and why. Newest at the bottom.\n\n",
    "facts": "# Facts\n\nVerified facts with `file:line`. Remove a line when it stops being true.\n\n",
}
MAX_HANDOFF_LINES = 15


def root():
    return os.environ.get("AGENT_TEAM_DIR", ".team")


def path_of(name):
    return os.path.join(root(), "memory", name + ".md")


class _Mutex:
    def __init__(self, name, wait=10.0):
        self.d = os.path.join(root(), "memory", "." + name + ".lock")
        self.wait = wait

    def __enter__(self):
        os.makedirs(os.path.dirname(self.d), exist_ok=True)
        deadline = time.time() + self.wait
        while True:
            try:
                os.mkdir(self.d)
                return self
            except FileExistsError:
                try:
                    if time.time() - os.path.getmtime(self.d) > 60:
                        os.rmdir(self.d)  # stale writer died mid-write
                        continue
                except OSError:
                    pass
                if time.time() > deadline:
                    raise SystemExit("memory busy: %s" % self.d)
                time.sleep(0.05)

    def __exit__(self, *exc):
        try:
            os.rmdir(self.d)
        except OSError:
            pass


def init():
    for name in FILES:
        p = path_of(name)
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(HEADERS[name])
    os.makedirs(os.path.join(root(), "handoffs"), exist_ok=True)
    print("memory ready in %s" % root())
    return 0


def add(name, author, text):
    if name not in FILES:
        print("unknown file %r, use one of %s" % (name, ", ".join(FILES)))
        return 2
    text = " ".join(text.split())
    if not text:
        print("empty text")
        return 2
    init_quiet()
    with _Mutex(name):
        with open(path_of(name), "a", encoding="utf-8") as f:
            f.write("- %s | %s | %s\n" % (time.strftime("%Y-%m-%d %H:%M"), author, text))
    print("added to %s" % name)
    return 0


def handoff(slug, author, body):
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in slug)[:60] or "handoff"
    lines = [l.rstrip() for l in body.strip().splitlines()]
    cut = len(lines) > MAX_HANDOFF_LINES
    lines = lines[:MAX_HANDOFF_LINES]
    init_quiet()
    p = os.path.join(root(), "handoffs", safe + ".md")
    with _Mutex("handoff-" + safe):
        with open(p, "w", encoding="utf-8") as f:
            f.write("# %s\n\nauthor: %s  \ntime: %s\n\n" % (safe, author, time.strftime("%Y-%m-%d %H:%M")))
            f.write("\n".join(lines) + "\n")
            if cut:
                f.write("\n(trimmed to %d lines: keep handoffs short)\n" % MAX_HANDOFF_LINES)
    print(p)
    return 0


def show(name=None, tail=None):
    names = [name] if name else list(FILES)
    for n in names:
        p = path_of(n)
        if not os.path.exists(p):
            continue
        with open(p, encoding="utf-8") as f:
            lines = f.read().splitlines()
        if tail:
            lines = [l for l in lines if l.startswith("- ")][-tail:]
        print("\n".join(lines))
    return 0


def search(term):
    term_l = term.lower()
    hits = 0
    for dirpath, _, files in os.walk(root()):
        if os.path.basename(dirpath) == "locks" or "/locks" in dirpath:
            continue
        for fn in sorted(files):
            if not fn.endswith(".md"):
                continue
            p = os.path.join(dirpath, fn)
            with open(p, encoding="utf-8") as f:
                for i, line in enumerate(f, 1):
                    if term_l in line.lower():
                        hits += 1
                        print("%s:%d: %s" % (p, i, line.rstrip()))
    if not hits:
        print("no matches")
    return 0


def init_quiet():
    for name in FILES:
        p = path_of(name)
        if not os.path.exists(p):
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(HEADERS[name])
    os.makedirs(os.path.join(root(), "handoffs"), exist_ok=True)


def main(argv=None):
    p = argparse.ArgumentParser(description="agent-team shared Markdown memory")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    a = sub.add_parser("add"); a.add_argument("file"); a.add_argument("author"); a.add_argument("text", nargs="+")
    h = sub.add_parser("handoff"); h.add_argument("slug"); h.add_argument("author")
    s = sub.add_parser("show"); s.add_argument("file", nargs="?"); s.add_argument("--tail", type=int)
    q = sub.add_parser("search"); q.add_argument("term")
    x = p.parse_args(argv)
    if x.cmd == "init":
        return init()
    if x.cmd == "add":
        return add(x.file, x.author, " ".join(x.text))
    if x.cmd == "handoff":
        return handoff(x.slug, x.author, sys.stdin.read())
    if x.cmd == "show":
        return show(x.file, x.tail)
    return search(x.term)


if __name__ == "__main__":
    sys.exit(main())
