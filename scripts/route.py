#!/usr/bin/env python3
"""agent-team router: suggest a tier, a team and a model per agent for a task.

Deterministic and dependency-free (Python 3.8+ stdlib only). It is a
heuristic, not a learned model: the orchestrator treats the output as advice
and may override it with a one-line reason.

Usage:
    python3 route.py "task description" [--files N] [--json]
    echo "task description" | python3 route.py -

Tiers:
    T0  trivial   answer / one-line edit            -> orchestrator alone or 1 Haiku agent
    T1  small     one file or one clear function    -> 1-2 specialists, no leads
    T2  medium    several files, one area           -> 1 lead + 2-5 specialists
    T3  large     cross-cutting / risky / unclear   -> all needed leads + specialists, Opus architect
"""
import argparse
import json
import re
import sys

# Model per specialist when the tier does not force otherwise.
DEFAULT_MODEL = {
    "code-scout": "haiku",
    "doc-researcher": "haiku",
    "architect": "opus",
    "backend-dev": "sonnet",
    "frontend-dev": "sonnet",
    "test-writer": "sonnet",
    "test-runner": "haiku",
    "security-auditor": "sonnet",
    "perf-analyst": "sonnet",
    "code-reviewer": "sonnet",
    "tech-writer": "haiku",
    "leak-checker": "haiku",
    "lead-research": "sonnet",
    "lead-build": "sonnet",
    "lead-quality": "sonnet",
    "lead-release": "haiku",
}

LEAD_OF = {
    "code-scout": "lead-research",
    "doc-researcher": "lead-research",
    "architect": "lead-build",
    "backend-dev": "lead-build",
    "frontend-dev": "lead-build",
    "test-writer": "lead-quality",
    "test-runner": "lead-quality",
    "security-auditor": "lead-quality",
    "perf-analyst": "lead-quality",
    "code-reviewer": "lead-quality",
    "tech-writer": "lead-release",
    "leak-checker": "lead-release",
}

# Signals: (regex, weight). Words in English, Russian and Ukrainian.
def _rx(words):
    return re.compile(r"(?<![\w])(?:" + "|".join(words) + r")", re.IGNORECASE)

TRIVIAL = _rx([r"typo", r"rename", r"explain", r"what does", r"опечат", r"переимен", r"перейменуй",
               r"объясни", r"поясни", r"что делает", r"що робить", r"one[- ]line", r"comment"])
CODE = _rx([r"implement", r"add", r"fix", r"bug", r"write", r"function", r"endpoint", r"script",
            r"реализ", r"добав", r"исправ", r"напиши", r"функци", r"реаліз", r"додай", r"виправ", r"напиши"])
TESTS = _rx([r"test", r"pytest", r"jest", r"coverage", r"тест"])
FRONT = _rx([r"ui", r"frontend", r"react", r"vue", r"css", r"html", r"component", r"page", r"button",
             r"интерфейс", r"кнопк", r"сторінк", r"страниц", r"фронт"])
BACK = _rx([r"api", r"backend", r"server", r"database", r"sql", r"migration", r"endpoint", r"queue",
            r"бэкенд", r"бекенд", r"база", r"сервер", r"міграц", r"миграц"])
RISK = _rx([r"security", r"auth", r"password", r"secret", r"token", r"payment", r"billing", r"money",
            r"permission", r"crypto", r"concurren", r"race", r"migration", r"production", r"prod\b",
            r"безопас", r"безпек", r"оплат", r"платеж", r"платіж", r"деньг", r"гроші", r"права доступ"])
PERF = _rx([r"slow", r"perf", r"latency", r"memory leak", r"optimi[sz]", r"benchmark",
            r"медлен", r"повільн", r"оптимиз", r"оптиміз", r"производит", r"продуктивн"])
DESIGN = _rx([r"architect", r"design", r"refactor", r"redesign", r"rewrite", r"system", r"across",
              r"whole", r"entire", r"all modules", r"архитект", r"архітект", r"рефактор", r"переписа",
              r"весь проект", r"увесь", r"всю систем"])
RESEARCH = _rx([r"investigate", r"research", r"find out", r"why", r"root cause", r"compare", r"audit",
                r"исслед", r"дослід", r"разбер", r"розбер", r"почему", r"чому", r"аудит", r"сравни", r"порівн"])
DOCS = _rx([r"readme", r"docs?\b", r"documentation", r"changelog", r"release", r"publish",
            r"документ", r"реліз", r"релиз", r"опубл"])


def count(rx, text):
    return len(rx.findall(text))


def route(task, files=None):
    t = task or ""
    words = len(t.split())
    s = {
        "trivial": count(TRIVIAL, t),
        "code": count(CODE, t),
        "tests": count(TESTS, t),
        "front": count(FRONT, t),
        "back": count(BACK, t),
        "risk": count(RISK, t),
        "perf": count(PERF, t),
        "design": count(DESIGN, t),
        "research": count(RESEARCH, t),
        "docs": count(DOCS, t),
    }
    n_files = files if files is not None else len(set(re.findall(r"[\w./-]+\.[a-z]{1,5}\b", t)))

    # Complexity score: size + breadth + risk.
    score = 0
    score += 1 if words > 40 else 0
    score += 1 if words > 120 else 0
    score += min(n_files, 6) // 2
    score += 2 * min(s["design"], 2)
    score += 2 if s["risk"] else 0
    score += 1 if (s["front"] and s["back"]) else 0
    score += 1 if s["perf"] else 0
    score += 1 if s["research"] and s["code"] else 0

    if s["trivial"] and score <= 1 and not s["risk"]:
        tier = "T0"
    elif score <= 2:
        tier = "T1"
    elif score <= 5:
        tier = "T2"
    else:
        tier = "T3"

    team = []

    def add(name):
        if name not in team:
            team.append(name)

    if tier == "T0":
        if s["code"] or s["trivial"]:
            add("code-scout")
    else:
        if s["research"] or tier == "T3" or n_files > 3:
            add("code-scout")
        if tier == "T3" or (s["design"] and tier == "T2"):
            add("architect")
        if s["code"] or s["design"] or s["front"] or s["back"] or s["tests"]:
            if s["front"]:
                add("frontend-dev")
            if s["back"] or not s["front"]:
                add("backend-dev")
            if s["tests"] or tier in ("T2", "T3"):
                add("test-writer")
            add("test-runner")
        if s["risk"]:
            add("security-auditor")
        if s["perf"]:
            add("perf-analyst")
        if tier in ("T2", "T3") and (s["code"] or s["design"]):
            add("code-reviewer")
        if s["docs"]:
            add("tech-writer")
        if s["docs"] and re.search(r"publish|release|опубл|реліз|релиз", t, re.IGNORECASE):
            add("leak-checker")
        if s["research"] and not s["code"]:
            add("doc-researcher")
        if not team:
            add("backend-dev")

    # Small tasks: the implementer can be cheaper.
    models = {name: DEFAULT_MODEL[name] for name in team}
    if tier == "T1" and not s["risk"]:
        for name in ("backend-dev", "frontend-dev", "test-writer"):
            if name in models and words < 40 and n_files <= 1:
                models[name] = "haiku"
    if tier == "T3":
        for name in ("backend-dev", "frontend-dev", "code-reviewer"):
            if name in models and s["risk"]:
                models[name] = "opus" if name == "code-reviewer" else "sonnet"

    leads = []
    if tier in ("T2", "T3"):
        for name in team:
            lead = LEAD_OF.get(name)
            if lead and lead not in leads:
                leads.append(lead)
        if tier == "T2":
            # Medium tasks: one lead. Code changes -> lead-build, else the busiest area.
            counts = {l: sum(1 for n in team if LEAD_OF.get(n) == l) for l in leads}
            if "lead-build" in leads:
                leads = ["lead-build"]
            else:
                leads = [max(leads, key=lambda l: counts[l])] if leads else []
    for lead in leads:
        models[lead] = DEFAULT_MODEL[lead]

    orchestrator_model = "opus" if tier == "T3" else "sonnet"
    reason = (
        "score=%d words=%d files=%d signals=%s"
        % (score, words, n_files, ",".join(k for k, v in s.items() if v) or "none")
    )
    return {
        "tier": tier,
        "orchestrator_model": orchestrator_model,
        "leads": leads,
        "specialists": [n for n in team],
        "models": models,
        "agents_total": len(team) + len(leads),
        "reason": reason,
        "note": "Heuristic advice. Escalate a failed Haiku step to Sonnet, a twice-failed Sonnet step to Opus.",
    }


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("task", help="task text, or '-' to read stdin")
    p.add_argument("--files", type=int, default=None, help="number of files the task touches, if known")
    p.add_argument("--json", action="store_true", help="print JSON only")
    a = p.parse_args(argv)
    task = sys.stdin.read() if a.task == "-" else a.task
    r = route(task, a.files)
    if a.json:
        print(json.dumps(r, ensure_ascii=False))
        return 0
    print("tier: %s   orchestrator: %s   agents: %d" % (r["tier"], r["orchestrator_model"], r["agents_total"]))
    for lead in r["leads"]:
        print("  lead        %-18s %s" % (lead, r["models"][lead]))
    for name in r["specialists"]:
        print("  specialist  %-18s %s" % (name, r["models"][name]))
    print("why: " + r["reason"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
