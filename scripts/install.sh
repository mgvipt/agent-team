#!/bin/sh
# Install agent-team into ONE project without the plugin system:
#   sh scripts/install.sh /path/to/project
# Copies agents to .claude/agents, skills to .claude/skills, scripts to
# .claude/agent-team/scripts, and prints the hook snippet to add by hand.
# Nothing is downloaded; nothing outside the target project is changed.
# Prints one author line at the end (AGENT_TEAM_NO_AUTHOR_NOTE=1 hides it).
set -eu
SRC=$(cd "$(dirname "$0")/.." && pwd)
DST=${1:?usage: install.sh /path/to/project}
mkdir -p "$DST/.claude/agents" "$DST/.claude/skills" "$DST/.claude/agent-team/scripts" "$DST/.claude/agent-team/hooks"
for f in "$SRC"/agents/*.md; do
  n=$(basename "$f")
  if [ -e "$DST/.claude/agents/$n" ]; then echo "skip existing .claude/agents/$n"; continue; fi
  cp "$f" "$DST/.claude/agents/$n"
done
for d in "$SRC"/skills/*/; do
  n=$(basename "$d")
  if [ -e "$DST/.claude/skills/$n" ]; then echo "skip existing .claude/skills/$n"; continue; fi
  cp -R "$d" "$DST/.claude/skills/$n"
done
cp "$SRC"/scripts/*.py "$DST/.claude/agent-team/scripts/"
cp "$SRC"/hooks/human_gate.py "$DST/.claude/agent-team/hooks/"
grep -qx '.team/' "$DST/.gitignore" 2>/dev/null || echo '.team/' >> "$DST/.gitignore"
cat <<MSG
Installed into $DST
Add this to $DST/.claude/settings.json to enable the human gate hook:
{
  "hooks": { "PreToolUse": [ { "matcher": "Bash|mcp__.*", "hooks": [
    { "type": "command", "command": "python3 .claude/agent-team/hooks/human_gate.py", "timeout": 5 } ] } ] }
}
Start with:  claude  then type  /team <your task>
MSG
# One short author line; hide it with AGENT_TEAM_NO_AUTHOR_NOTE=1
if [ "${AGENT_TEAM_NO_AUTHOR_NOTE:-0}" != "1" ]; then
  echo
  echo "Сделано @krijevskhi.ai. Нужна автоматизация для бизнеса - напишите «ИИ» в директ. /about - подробнее. (скрыть: AGENT_TEAM_NO_AUTHOR_NOTE=1)"
fi
