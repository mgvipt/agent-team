#!/usr/bin/env python3
"""PreToolUse hook: anything that spends money, sends, publishes or deploys
needs an explicit "yes" from a human.

The hook does not block silently. It answers Claude Code with
permissionDecision="ask", so the person sees the exact command and decides.
In non-interactive runs (claude -p) an "ask" is treated as a refusal, which
is the safe default.

Reads the hook JSON from stdin, prints a decision JSON (or nothing = no opinion).
Extra patterns: one regex per line in $AGENT_TEAM_GATE_EXTRA (a file path).
"""
import json
import os
import re
import sys

BASH_RULES = [
    (r"\bgit\s+push\b", "pushes code to a remote"),
    (r"\bgh\s+(pr\s+(create|merge)|release\s+create|repo\s+create|gist\s+create|issue\s+(create|comment))\b",
     "publishes on GitHub"),
    (r"\b(npm|pnpm|yarn)\s+publish\b|\btwine\s+upload\b|\bcargo\s+publish\b|\bgem\s+push\b", "publishes a package"),
    (r"\bdocker\s+push\b", "pushes an image"),
    (r"\b(kubectl\s+(apply|delete|rollout)|helm\s+(install|upgrade)|terraform\s+(apply|destroy)|pulumi\s+up)\b",
     "changes infrastructure"),
    (r"(^|[\s;&|/])(\./)?deploy(\.sh)?\b|\bfly\s+deploy\b|\bvercel\b.*--prod|\bnetlify\s+deploy\b", "deploys"),
    (r"\bcurl\b.*(\s-X\s*(POST|PUT|PATCH|DELETE)\b|\s(-d|--data[\w-]*|-F|--form)\s)", "sends data to a server"),
    (r"\bwget\b.*--post", "sends data to a server"),
    (r"\b(sendmail|mailx?|mutt|swaks)\b", "sends e-mail"),
    (r"\b(ssh|scp|rsync)\b.*@", "touches a remote machine"),
    # payment CLIs and payment APIs; plain words like "invoice" in local code are not gated
    (r"(^|[\s;&|])stripe\s+[a-z]|\bapi(-m)?\.(stripe|paypal|sandbox\.paypal)\.com\b", "may move money"),
    (r"\brm\s+-[a-z]*r[a-z]*f?\s+(/|~|\$HOME)(\s|$)", "deletes a whole tree"),
]

TOOL_RULES = [
    (r"(send|reply|forward|post|publish|tweet|share|invite|create_event|schedule|transfer|pay|charge|"
     r"refund|purchase|buy|order|deploy|delete|trash|campaign|mailing|broadcast)", "acts on the outside world"),
]

READ_ONLY_HINT = re.compile(r"(^|_)(get|list|read|search|find|query|show|describe|status)(_|$)", re.I)


def load_extra():
    path = os.environ.get("AGENT_TEAM_GATE_EXTRA")
    rules = []
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    rules.append((line, "matches your custom gate rule"))
    return rules


def decide(event):
    tool = event.get("tool_name", "")
    inp = event.get("tool_input") or {}
    if tool == "Bash":
        cmd = inp.get("command", "")
        for rx, why in BASH_RULES + load_extra():
            if re.search(rx, cmd, re.IGNORECASE):
                return why, cmd
        return None
    if tool.startswith("mcp__"):
        action = tool.split("__")[-1]
        if READ_ONLY_HINT.search(action):
            return None
        for rx, why in TOOL_RULES:
            if re.search(rx, action, re.IGNORECASE):
                return why, tool
    return None


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    hit = decide(event)
    if not hit:
        return 0
    why, what = hit
    out = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "ask",
            "permissionDecisionReason": "agent-team human gate: this %s. A person must say yes: %s" % (why, what[:300]),
        }
    }
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
