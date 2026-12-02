---
name: leak-scan
description: Check a repository for secrets, personal data, internal hostnames, absolute paths and your own private words before publishing it. Use when the user wants to open-source, share, publish or push code, or asks "is anything private in here?".
---

# Leak scan before publishing

1. Ask the user (or reuse) a **private terms file outside the repository**: one word per line - company and product names, domains, server names, staff and client names, internal project names. Never create it inside the repo and never commit it.
2. Find the scripts folder (`${CLAUDE_PLUGIN_ROOT}/scripts`, or `.claude/agent-team/scripts` for a project install).
3. Run: `python3 <scripts>/leak_scan.py <repo> --terms <terms-file>`
   - default scans git-tracked files (what would be published); add `--all-files` to scan everything.
   - also scan history if the repo already has commits: `git -C <repo> log -p | python3 <scripts>/leak_scan.py /dev/stdin --terms <terms-file>`.
4. For each finding decide: real leak (remove it, rewrite history if already committed) or false positive (rename the example, or add `leak-scan: allow` on that line with a reason).
5. Report: number of findings before and after, and the verdict CLEAN / BLOCKED. Values are printed masked; never print them unmasked.

Publishing itself (push, release, package upload) needs an explicit "yes" from the human.
