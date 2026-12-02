#!/usr/bin/env python3
"""agent-team file locks for parallel Claude Code sessions and subagents.

One lock = one directory created atomically with os.mkdir (works on any
local filesystem, no daemon). Each lock stores who holds it, why and until when.

Usage:
    lock.py acquire <path> <owner> [--ttl 1800] [--reason TEXT]
    lock.py release <path> <owner>
    lock.py check   <path> [--owner NAME]   exit 0 = free or yours, 3 = held by someone else
    lock.py list
    lock.py takeover <path> <owner> --reason TEXT   only for an expired lock

Locks live in $AGENT_TEAM_DIR/locks (default: ./.team/locks).
Exit codes: 0 ok, 2 usage error, 3 held by another owner, 4 not your lock.
"""
import argparse
import hashlib
import json
import os
import sys
import time


def base_dir():
    return os.path.join(os.environ.get("AGENT_TEAM_DIR", ".team"), "locks")


def norm(path):
    return os.path.normpath(path).replace(os.sep, "/").lstrip("./") or path


def lock_dir(path):
    key = norm(path)
    digest = hashlib.sha1(key.encode("utf-8")).hexdigest()[:16]
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in key)[-60:]
    return os.path.join(base_dir(), "%s__%s" % (safe, digest))


def read_info(d):
    try:
        with open(os.path.join(d, "info.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def write_info(d, info):
    tmp = os.path.join(d, "info.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(d, "info.json"))


def expired(info, now=None):
    if not info:
        return True
    return (now or time.time()) > info.get("until", 0)


def remove(d):
    for name in os.listdir(d):
        os.remove(os.path.join(d, name))
    os.rmdir(d)


def acquire(path, owner, ttl, reason):
    os.makedirs(base_dir(), exist_ok=True)
    d = lock_dir(path)
    now = time.time()
    info = {"path": norm(path), "owner": owner, "reason": reason, "since": now, "until": now + ttl}
    try:
        os.mkdir(d)
    except FileExistsError:
        cur = read_info(d)
        if cur and cur.get("owner") == owner:
            cur["until"] = now + ttl
            write_info(d, cur)
            print("renewed %s by %s" % (norm(path), owner))
            return 0
        who = cur.get("owner") if cur else "unknown"
        left = int(cur.get("until", now) - now) if cur else 0
        state = "EXPIRED %ds ago" % -left if left < 0 else "%ds left" % left
        print("BUSY %s held by %s (%s): %s" % (norm(path), who, state, (cur or {}).get("reason", "")))
        return 3
    write_info(d, info)
    print("locked %s by %s for %ds" % (norm(path), owner, ttl))
    return 0


def release(path, owner):
    d = lock_dir(path)
    if not os.path.isdir(d):
        print("free %s" % norm(path))
        return 0
    cur = read_info(d)
    if cur and cur.get("owner") != owner:
        print("NOT YOURS %s held by %s" % (norm(path), cur.get("owner")))
        return 4
    remove(d)
    print("released %s" % norm(path))
    return 0


def check(path, owner=None):
    d = lock_dir(path)
    cur = read_info(d) if os.path.isdir(d) else None
    if not cur or expired(cur) or (owner and cur.get("owner") == owner):
        print("free %s" % norm(path) if not cur or expired(cur) else "yours %s" % norm(path))
        return 0
    print("BUSY %s held by %s: %s" % (norm(path), cur.get("owner"), cur.get("reason", "")))
    return 3


def takeover(path, owner, reason, ttl):
    d = lock_dir(path)
    cur = read_info(d) if os.path.isdir(d) else None
    if cur and not expired(cur):
        print("REFUSED %s is still held by %s; ask them or wait" % (norm(path), cur.get("owner")))
        return 3
    if os.path.isdir(d):
        remove(d)
    rc = acquire(path, owner, ttl, "TAKEOVER from %s: %s" % ((cur or {}).get("owner", "?"), reason))
    log = os.path.join(os.path.dirname(base_dir()), "memory", "board.md")
    os.makedirs(os.path.dirname(log), exist_ok=True)
    with open(log, "a", encoding="utf-8") as f:
        f.write("- %s takeover `%s` by %s from %s: %s\n" % (
            time.strftime("%Y-%m-%d %H:%M"), norm(path), owner, (cur or {}).get("owner", "?"), reason))
    return rc


def list_locks():
    d = base_dir()
    if not os.path.isdir(d):
        print("no locks")
        return 0
    now = time.time()
    rows = 0
    for name in sorted(os.listdir(d)):
        info = read_info(os.path.join(d, name))
        if not info:
            continue
        rows += 1
        left = int(info["until"] - now)
        state = "expired" if left < 0 else "%ds" % left
        print("%-40s %-16s %-8s %s" % (info["path"], info["owner"], state, info.get("reason", "")))
    if not rows:
        print("no locks")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="agent-team file locks")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("acquire"); a.add_argument("path"); a.add_argument("owner")
    a.add_argument("--ttl", type=int, default=1800); a.add_argument("--reason", default="")
    r = sub.add_parser("release"); r.add_argument("path"); r.add_argument("owner")
    c = sub.add_parser("check"); c.add_argument("path"); c.add_argument("--owner")
    t = sub.add_parser("takeover"); t.add_argument("path"); t.add_argument("owner")
    t.add_argument("--reason", required=True); t.add_argument("--ttl", type=int, default=1800)
    sub.add_parser("list")
    x = p.parse_args(argv)
    if x.cmd == "acquire":
        return acquire(x.path, x.owner, x.ttl, x.reason)
    if x.cmd == "release":
        return release(x.path, x.owner)
    if x.cmd == "check":
        return check(x.path, x.owner)
    if x.cmd == "takeover":
        return takeover(x.path, x.owner, x.reason, x.ttl)
    return list_locks()


if __name__ == "__main__":
    sys.exit(main())
