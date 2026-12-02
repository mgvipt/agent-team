#!/usr/bin/env python3
"""Benchmark: the same small coding task done three ways.

    solo    one session on the strongest model, no agents (how most people work)
    solo-sonnet  the same on Sonnet: shows how much of the saving is just the cheaper model
    swarm   "big swarm" style: every lead and specialist called, all on the
            strongest model, no routing (what 60-98-agent frameworks encourage)
    routed  agent-team: orchestrator sizes the team and picks a model per agent

Each run gets a fresh copy of bench/fixture in a temp folder, only project
settings, no MCP servers. Tokens, cost and time come from Claude Code's own
`--output-format json` report; correctness = the fixture's unit tests.

Usage: python3 bench/run.py [solo swarm routed] [--fixture fixture|fixture2|fixture3] [--reps 1] [--budget 5] [--strong opus]
Costs real usage of your Claude account (a few dollars at API prices).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
TASKS = {
    "fixture": ("Implement the three functions in textkit.py so that all tests in tests/ pass "
                "(run: python3 -m unittest discover -s tests). Do not change the tests."),
    "fixture2": ("Do everything described in TASK.md (two bugs and three features across todo/models.py, "
                 "todo/storage.py and todo/cli.py). All tests must pass: python3 -m unittest discover -s tests. "
                 "Do not change the tests."),
    "fixture3": ("Do everything described in TASK.md: a money refactor (new invoicer/money.py, Decimal everywhere), "
                 "three bugs and five features across the six modules of invoicer/ (models, pricing, discounts, "
                 "storage, report, cli). All 29 tests in tests/ must pass: python3 -m unittest discover -s tests. "
                 "Do not change the tests."),
}

PROMPTS = {
    "solo": "{task}",
    "solo-sonnet": "{task}",
    "swarm": (
        "Use the full agent team for this task, like a big swarm: first call ALL four leads "
        "(lead-research, lead-build, lead-quality, lead-release), then call code-scout, architect, "
        "backend-dev, test-writer, test-runner, code-reviewer, security-auditor and tech-writer. "
        "Pass model \"{strong}\" to every agent. Do not do the work yourself, delegate it.\n\nTask: {task}"),
    "routed": "/agent-team:team {task}",
}
MAIN_MODEL = {"solo": "{strong}", "solo-sonnet": "sonnet", "swarm": "{strong}", "routed": "sonnet"}


def one_run(mode, strong, budget, fixture):
    work = tempfile.mkdtemp(prefix="agent-team-bench-%s-" % mode)
    shutil.copytree(os.path.join(HERE, fixture), work, dirs_exist_ok=True)
    cmd = [
        "claude", "-p", PROMPTS[mode].format(strong=strong, task=TASKS[fixture]),
        "--model", MAIN_MODEL[mode].format(strong=strong),
        "--output-format", "json",
        "--setting-sources", "project",
        "--strict-mcp-config",
        "--no-session-persistence",
        "--max-budget-usd", str(budget),
        "--allowedTools", "Read,Edit,Write,Glob,Grep,Bash,Agent,Skill",
    ]
    if not mode.startswith("solo"):
        cmd += ["--plugin-dir", REPO]
    t0 = time.time()
    p = subprocess.run(cmd, cwd=work, capture_output=True, text=True, timeout=1800)
    wall = time.time() - t0
    try:
        rep = json.loads(p.stdout)
    except ValueError:
        rep = {"error": (p.stdout + p.stderr)[-500:]}
    t = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=work,
                       capture_output=True, text=True)
    tests_ok = t.returncode == 0
    mu = rep.get("modelUsage") or {}
    tokens = {}
    for model, u in mu.items():
        tokens[model] = {
            "in": u.get("inputTokens", 0),
            "out": u.get("outputTokens", 0),
            "cache_read": u.get("cacheReadInputTokens", 0),
            "cache_write": u.get("cacheCreationInputTokens", 0),
            "usd": round(u.get("costUSD", 0), 4),
        }
    total_tokens = sum(v["in"] + v["out"] + v["cache_read"] + v["cache_write"] for v in tokens.values())
    shutil.rmtree(work, ignore_errors=True)
    return {
        "mode": mode,
        "fixture": fixture,
        "tests_pass": tests_ok,
        "cost_usd": round(rep.get("total_cost_usd", 0) or 0, 4),
        "total_tokens": total_tokens,
        "output_tokens": sum(v["out"] for v in tokens.values()),
        "wall_s": round(wall, 1),
        "turns": rep.get("num_turns"),
        "per_model": tokens,
        "summary": (rep.get("result") or "")[-600:],
        "error": rep.get("error") or (rep.get("subtype") if rep.get("is_error") else None),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("modes", nargs="*", default=["solo", "swarm", "routed"])
    ap.add_argument("--reps", type=int, default=1)
    ap.add_argument("--budget", type=float, default=5.0)
    ap.add_argument("--strong", default="opus")
    ap.add_argument("--fixture", default="fixture", choices=sorted(TASKS))
    ap.add_argument("--out", default=os.path.join(HERE, "results.jsonl"))
    a = ap.parse_args()
    for _ in range(a.reps):
        for mode in a.modes:
            r = one_run(mode, a.strong, a.budget, a.fixture)
            r["date"] = time.strftime("%Y-%m-%d")
            print(json.dumps(r))
            with open(a.out, "a", encoding="utf-8") as f:
                f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
