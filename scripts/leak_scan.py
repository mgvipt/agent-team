#!/usr/bin/env python3
"""agent-team leak scan: run before you publish a repository.

Finds secrets and personal/company data in text files:
  * keys and tokens (private keys, cloud/API/bot tokens, JWT, "password = ...")
  * e-mail addresses, phone numbers, IPv4 addresses
  * absolute home paths that reveal user names or server layout
  * YOUR private words: company name, domains, staff and client names, server
    names. Put them in a terms file that is NOT inside the repository
    (one term per line, case-insensitive) and pass --terms FILE.

Usage:
    leak_scan.py [PATH ...] [--terms FILE] [--all-files]
By default only files tracked by git are scanned (what would be published);
--all-files walks the directory instead. Exit 0 = clean, 1 = findings.
Matches are printed masked so the report itself does not leak.
A line containing the marker  leak-scan: allow  is skipped.
"""
import argparse
import os
import re
import subprocess
import sys

ALLOW_MARK = "leak-scan" + ": allow"
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".team"}
SAFE_EMAIL_DOMAINS = ("example.com", "example.org", "example.net", "users.noreply.github.com", "noreply.anthropic.com")
SAFE_EMAILS = ("noreply" + "@" + "anthropic.com",)

PATTERNS = [
    ("private-key", r"-----BEGIN [A-Z ]*PRIV" r"ATE KEY-----"),
    ("aws-key", r"\bAKIA[0-9A-Z]{16}\b"),
    ("github-token", r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    ("anthropic-key", r"\bsk-" r"ant-[A-Za-z0-9_-]{20,}"),
    ("openai-key", r"\bsk-(?:proj-)?[A-Za-z0-9]{32,}"),
    ("slack-token", r"\bxox[abposr]-[A-Za-z0-9-]{10,}"),
    ("google-key", r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ("telegram-bot-token", r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b"),
    ("jwt", r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    ("assigned-secret",
     r"(?i)\b(?:api[_-]?key|secret|token|passw(?:or)?d|auth|bearer)\b[\"']?\s*[:=]\s*[\"'][^\"'\s$<{]{8,}[\"']"),
    ("chat-id", r"(?i)\bchat[_-]?id\b[\"']?\s*[:=]\s*[\"']?-?\d{5,}"),
    ("email", r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    ("phone", r"(?<![\w.])\+\d[\d ()-]{8,16}\d\b|(?<![\w.])\b0\d{2}[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}\b"),
    ("ipv4", r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])"),
    ("home-path", r"(?<![\w$])(?:/(?:" + "ro" + "ot|home/[a-z_][\\w-]*|Users/[A-Za-z][\\w.-]*)/|[A-Za-z]:\\\\Users\\\\)"),
]
COMPILED = [(n, re.compile(p)) for n, p in PATTERNS]
SAFE_IPS = {"0.0.0.0", "127.0.0.1", "255.255.255.255"}


def mask(s):
    s = s.strip()
    if len(s) <= 6:
        return s[0] + "***"
    return s[:3] + "***" + s[-2:]


def ip_ok(ip):
    parts = ip.split(".")
    if any(int(p) > 255 for p in parts):
        return True  # not an IP (version string etc.)
    if ip in SAFE_IPS or ip.startswith(("10.", "192.168.", "127.")):
        return True
    if ip.startswith(("192.0.2.", "198.51.100.", "203.0.113.")):
        return True  # documentation ranges
    return False


def is_safe(kind, value):
    if kind == "email":
        v = value.lower()
        return v in SAFE_EMAILS or v.endswith(SAFE_EMAIL_DOMAINS) or v.endswith((".png", ".jpg", ".svg"))
    if kind == "ipv4":
        return ip_ok(value)
    if kind == "phone":
        digits = re.sub(r"\D", "", value)
        return len(set(digits)) <= 2  # 000-000-00-00 style placeholders
    return False


def git_files(path):
    try:
        out = subprocess.run(["git", "-C", path, "ls-files", "-z"], capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return None
    return [os.path.join(path, f) for f in out.stdout.decode("utf-8", "replace").split("\0") if f]


def walk(path):
    for dirpath, dirs, files in os.walk(path):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for fn in files:
            yield os.path.join(dirpath, fn)


def load_terms(path):
    if not path:
        return []
    terms = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            t = line.strip()
            if t and not t.startswith("#"):
                terms.append(t.lower())
    return terms


def scan_text(text, terms=()):
    """Yield (line_no, kind, masked_value) for one file's text."""
    for no, line in enumerate(text.splitlines(), 1):
        if ALLOW_MARK in line:
            continue
        for kind, rx in COMPILED:
            for m in rx.finditer(line):
                if not is_safe(kind, m.group(0)):
                    yield no, kind, mask(m.group(0))
        low = line.lower()
        for t in terms:
            if t in low:
                yield no, "private-term", mask(t)


def scan_paths(paths, terms=(), all_files=False):
    findings = []
    for root in paths:
        files = None if all_files or not os.path.isdir(root) else git_files(root)
        if files is None:
            files = list(walk(root)) if os.path.isdir(root) else [root]
        for fp in files:
            try:
                with open(fp, "rb") as f:
                    raw = f.read(2_000_000)
            except OSError:
                continue
            if b"\0" in raw[:4096]:
                continue  # binary
            text = raw.decode("utf-8", "replace")
            for no, kind, val in scan_text(text, terms):
                findings.append((os.path.relpath(fp, root if os.path.isdir(root) else "."), no, kind, val))
    return findings


def main(argv=None):
    p = argparse.ArgumentParser(description="scan a repository for leaks before publishing")
    p.add_argument("paths", nargs="*", default=["."])
    p.add_argument("--terms", help="file with private words, one per line (keep it OUTSIDE the repo)")
    p.add_argument("--all-files", action="store_true", help="scan every file, not only git-tracked ones")
    a = p.parse_args(argv)
    terms = load_terms(a.terms)
    findings = scan_paths(a.paths, terms, a.all_files)
    for path, no, kind, val in findings:
        print("%s:%d  %-18s %s" % (path, no, kind, val))
    print("leak-scan: %d finding(s), %d private term(s) checked" % (len(findings), len(terms)))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
