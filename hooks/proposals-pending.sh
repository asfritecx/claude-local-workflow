#!/usr/bin/env bash
# SessionStart hook: one line of context while docs/agent-knowledge/PROPOSALS.md holds unhandled proposals.
# Silent when the inbox is empty or missing; always exits 0.

f="${CLAUDE_PROJECT_DIR:-.}/docs/agent-knowledge/PROPOSALS.md"
[ -f "$f" ] || exit 0
n="$(grep -c '^## [0-9]\{4\}-[0-9]\{2\}-[0-9]\{2\}T' "$f" 2>/dev/null || true)"
[ "${n:-0}" -gt 0 ] 2>/dev/null || exit 0
echo "knowledge proposals pending: ${n} in docs/agent-knowledge/PROPOSALS.md -- validate each, then apply, reject or defer it (.claude/skills/local-workflow/references/knowledge-proposals.md)"
exit 0
