---
paths:
  - "CLAUDE.md"
  - "**/CLAUDE.md"
  - "CLAUDE.local.md"
---

# CLAUDE.md: keep it short, move growth out

- Before you change a `CLAUDE.md`, read https://code.claude.com/docs/en/memory.md (section "Write effective instructions") and https://code.claude.com/docs/en/best-practices.md (section "Keep CLAUDE.md short"). Name the pages and the date in your report.
- `CLAUDE.md` is the user's curated layer. Propose a change, and edit only when the user asks or approves. Subagents never edit it: they report a stale or oversized section.
- Keep only what every session needs and Claude cannot work out from the code: the commands that check work, conventions that differ from tool defaults, decisions that are not in the repo, the standing invariants, and anything corrected twice. Delete directory layouts, dependency lists and architecture overviews.
- Limits: the whole file stays under 200 lines. A section over 20 lines, or any multi-step procedure, moves out in the same pass. An `@path` import is not a move, because the imported file loads with `CLAUDE.md`.

| The section is… | Move it to |
| --- | --- |
| A multi-step procedure or a task-specific workflow | A skill (`.claude/skills/<name>/SKILL.md`) |
| True for only part of the codebase | A path-scoped rule (`.claude/rules/<topic>.md`) |
| One subsystem's knowledge that needs its own reader | A house agent: a `<prj>-<domain>-expert` from `.claude/skills/local-workflow/references/domain-expert-template.md`, with its note under `docs/agent-knowledge/domain/` |
| Something that must happen every time, with no exception | A hook or a permission rule |

- When a section moves, leave no copy behind. Tell the user which section went where, and get their approval before you create a skill or an agent.
- After every edit, run `wc -l CLAUDE.md` and report the line count and any section over 20 lines.
- `## Standing invariants` is the one home for the project's invariants, one line each. Agent and skill files point to it and never copy the list.
- Personal preferences go in a gitignored `CLAUDE.local.md`. If the project keeps an `AGENTS.md` for other tools, `CLAUDE.md` starts with an `@AGENTS.md` import and the limits count both files.
- After a large trim, run `/doctor prompt-audit` to find outdated and conflicting instructions.

Docs pages read 2026-11-21. This rule has no Codex twin: it governs Claude Code's `CLAUDE.md` only.
