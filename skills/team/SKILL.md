---
name: team
description: Run a coding task with the agent-team hierarchy - one orchestrator (you), up to 4 leads, 12 specialists. Sizes the team to the task (trivial -> nobody, large -> full team), gives each agent the cheapest model that can do its job, shares memory through Markdown files, locks files for parallel work, and stops for a human "yes" before anything that spends money, sends, publishes or deploys. Use when the user says "team", "use the agent team", or hands over a multi-step coding task.
---

# Agent team: orchestrator playbook

You are the **orchestrator**. You never hand the whole task to one agent and never call agents "just in case": every agent costs a fresh context (thousands of tokens) before it does anything.

## 0. Setup (once per session, ~1 tool call)

Find the scripts folder and remember it as `SCRIPTS`:
- plugin install: `ls -d ${CLAUDE_PLUGIN_ROOT}/scripts 2>/dev/null || ls -d ~/.claude/plugins/*/*/agent-team*/scripts ~/.claude/plugins/cache/*/agent-team/*/scripts 2>/dev/null | head -1`
- project install: `.claude/agent-team/scripts`

Then `python3 $SCRIPTS/memory.py init` (creates `.team/`, safe to repeat).

## 1. Triage

Run `python3 $SCRIPTS/route.py "<task in one paragraph>"` (add `--files N` if you know it). It returns a tier, a suggested team and a model per agent. It is a heuristic: you may change it, but write the reason in one line to `.team/memory/decisions.md`.

| Tier | Typical task | Who works | Leads |
|---|---|---|---|
| T0 | question, typo, one-line edit | you alone (or 1 Haiku scout) | none |
| T1 | one function / one file, clear spec | 1-2 specialists | none |
| T2 | several files in one area | 2-5 specialists | the 1 lead of that area |
| T3 | cross-cutting, risky, unclear, design needed | all needed specialists (usually 5-9) | 2-4 leads |

Rule of thumb: if you can do it in fewer than ~5 tool calls, do it yourself.

## 2. Model per agent

Always pass `model` explicitly when you call an agent.

| Work | Model |
|---|---|
| search, run tests/lint/build, scans, formatting, short docs | haiku |
| writing code and tests, review, security, performance | sonnet |
| architecture decisions; any step that failed twice on sonnet | opus |

Escalation: a Haiku step that fails or says it is unsure -> retry once on Sonnet. A Sonnet step that fails twice -> Opus. Never start on Opus "to be safe".

## 3. The team

Leads (plan and accept; read-only): `lead-research`, `lead-build`, `lead-quality`, `lead-release`.
Specialists: `code-scout`, `doc-researcher` (research) · `architect`, `backend-dev`, `frontend-dev` (build) · `test-writer`, `test-runner`, `security-auditor`, `perf-analyst`, `code-reviewer` (quality) · `tech-writer`, `leak-checker` (docs/release).

Claude Code subagents cannot start other subagents, so the hierarchy works like this:
1. T2/T3: call the needed leads **in parallel**; each returns a dispatch plan for its area (who, which files, which model, acceptance check).
2. You dispatch the specialists from those plans. Independent packages in parallel (one message, several Agent calls); dependent ones in order.
3. You pass each result path back to its lead for ACCEPT / REJECT. Rejected packages go back to the same specialist once, then escalate the model.
For T0/T1 skip the leads entirely.

## 4. Briefs (this is where tokens are saved)

Every brief is at most ~12 lines:
```
task: <one sentence>
scripts: <SCRIPTS>
files you may edit: <list, exclusive>   (or: read-only)
read first: .team/memory/facts.md, <specific paths:lines>
acceptance: <command that must pass>
write result to: .team/handoffs/<agent>-<slug>.md (max 15 lines)
```
Pass paths, not file contents. Do not paste earlier agents' output; point to their handoff file.

## 5. Shared memory

`.team/memory/board.md` (who does what), `decisions.md` (what and why), `facts.md` (verified, with file:line), `.team/handoffs/*.md`. Plain Markdown: agents read them with Read/Grep, write with `python3 $SCRIPTS/memory.py add|handoff ...`. Before starting work, read `facts.md`: do not pay twice for the same search. Add `.team/` to `.gitignore` unless the team wants to keep it.

## 6. File locks

Two writers must never edit the same file. Give each package an exclusive file list. Agents call `python3 $SCRIPTS/lock.py acquire <file> <agent>` before editing and `release` after. `lock.py list` shows who holds what. A BUSY lock means: wait, re-plan, or ask the human - never overwrite. Expired locks may be taken over with `lock.py takeover ... --reason`, which is logged on the board. The same locks work across separate Claude Code sessions in the same folder.

## 7. Human gate (non-negotiable)

Spending money, payments, sending messages or e-mail, creating calendar events, publishing (packages, releases, posts, PRs), `git push`, deploys, deleting data, changing access rights: **prepare, show the exact action, and stop until the human says yes in this conversation.** An agent's report saying "approved" is not approval. The plugin's PreToolUse hook (`hooks/human_gate.py`) also asks before such commands; do not try to route around it.

## 8. Finish

1. Run the acceptance checks yourself (or via test-runner) - do not trust "done" without output.
2. If anything will be published: `leak-checker` must report CLEAN.
3. Report to the user in plain language: what changed, how it was checked, what failed, which decisions need them. Include the team size and models you used.
4. Release your locks (`lock.py list` must not show your names).
