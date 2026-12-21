#!/usr/bin/env bash
# SubagentStop and PostToolUse (SubagentHandback) hook: files an agent's knowledge proposals in docs/agent-knowledge/PROPOSALS.md.
# Capture only: prints nothing, never blocks, exits 0 on every failure (.claude/skills/local-workflow/references/knowledge-proposals.md).

command -v python3 >/dev/null 2>&1 || exit 0

# Claude never sees exit-0 stderr, so the main thread checks the inbox itself after every agent returns.
python3 -I -W ignore "$(dirname "$0")/knowledge-proposal-capture.py" >/dev/null
exit 0
