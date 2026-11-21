---
paths:
  - ".claude/**/*"
---

# `.claude/` files follow the Anthropic docs

- Before you create or change a file under `.claude/`, read the current Anthropic docs page for that file type and follow it. Do not work from memory: these pages change between Claude Code releases.
- Fetch the raw `.md` page, not a search-engine copy. Under `/local-workflow`, get it through `research-specialist`, which checks `docs/agent-knowledge/research/claude-code-subagents.md` first (fetch date and TTL are at the top of that note).

| File | Docs page |
| --- | --- |
| `.claude/rules/*.md` | https://code.claude.com/docs/en/memory.md (section "Organize rules with `.claude/rules/`") |
| `.claude/skills/*/SKILL.md` and its `references/`, `scripts/` | https://code.claude.com/docs/en/skills.md |
| `.claude/agents/*.md` | https://code.claude.com/docs/en/sub-agents.md |
| `.claude/hooks/*` and the `hooks` block in `settings.json` | https://code.claude.com/docs/en/hooks.md and https://code.claude.com/docs/en/hooks-guide.md |
| `.claude/settings.json`, `.claude/settings.local.json` | https://code.claude.com/docs/en/settings.md and https://code.claude.com/docs/en/permissions.md |
| MCP servers (`.mcp.json`, `mcp__*` permission entries) | https://code.claude.com/docs/en/mcp.md |
| Which mechanism to use at all | https://code.claude.com/docs/en/features-overview.md and https://code.claude.com/docs/en/best-practices.md |
| Layout of the folder | https://code.claude.com/docs/en/claude-directory.md |

- A page not listed here: find it in https://code.claude.com/docs/llms.txt.
- Check a version-gated feature against `claude --version` before you rely on it.
- In your report, name the page you read and the date. If the docs and a project file disagree, follow the docs and report the project file as stale.
- Project conventions add to the docs and never replace them: `.claude/rules/agents-roster.md` for agents, `.claude/skills/local-workflow/references/rule-capture.md` for rules.

URLs checked against `llms.txt` on 2026-11-21. This rule has no Codex twin: it governs `.claude/` files only.
