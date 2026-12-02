# Ruflo review (read-only)

Snapshot read on 2026-12-02: `ruvnet/ruflo` main, commit `d767901`, package `claude-flow` 3.82.0, MIT license.
Nothing from it was installed or executed; this is a reading of the source.

## What it is
- A large TypeScript/Rust/Node project (~1.2 million lines of code in tracked `.ts/.js/.mjs/.cjs/.rs/.py` files).
- 108 agent definitions in `.claude/agents` (386 agent Markdown files across the whole repo), grouped as core, swarm, hive-mind (queen, workers, scouts), consensus, github, sparc, optimisation and more.
- Hooks on every prompt, Bash call, edit, session start and end run `node .claude/helpers/hook-handler.cjs ...`.
- An MCP server (`claude-flow`) provides memory, swarm and routing tools; agent prompts call those MCP tools directly.

## What really works as described
- Hierarchy and roles exist as prompt files; they are a useful catalogue of role ideas.
- The default router (`.claude/helpers/router.cjs`) is a static keyword table; its own header says it is "not a learned model" and confidence is a fixed prior. A learned router exists in the wider package but needs the runtime.
- Model tiers (Haiku / Sonnet / Opus) appear in scripts and benchmarks; the "-50 % tokens" style claims could not be verified from the repository itself, and we did not find them stated as a measured result in the README.

## Risks for a careful user
- **Unpinned code:** ~2,400 references to `npx <package>@latest` (e.g. `@claude-flow/cli@latest`, `ruflo@latest`, `agentdb@latest`). Every run may execute a newer, unreviewed version.
- **Broad permissions** in the shipped `.claude/settings.json`: allow `Bash(npx:*)`, `Bash(node:*)`, `Bash(git push)`, all `mcp__claude-flow__*` tools.
- **Blocking hook:** the PreToolUse Bash hook uses `onFailure: block`, so a broken helper stops all shell commands.
- **External services:** `.claude/mcp.json` points to a cloud MCP server configured with Supabase URL/key variables.
- **Many overlapping roles:** several coordinators (queen, hierarchical, mesh, adaptive, collective-intelligence) and several reviewers; each called agent costs a fresh context.
- Pushing in the auto-commit helper is opt-in (`AUTO_PUSH=true`), which is good.

## What agent-team takes from it (ideas only)
Hierarchy (queen -> workers), per-task model choice, shared memory. Implemented from scratch, small, without a runtime. See NOTICE.md.
