---
name: playwright-setup
description: Set up a Playwright end-to-end suite in the current project with the decisions made explicit (server launch, authentication, disposable-data latches, browsers, HTTPS, CI), and say where it stops and the Chrome DevTools pass (devtools-test) begins. Use when a project has a web UI and no Playwright suite yet, when asked to set up Playwright or add end-to-end tests, or when an existing suite needs the standard config, latches or CI job. Writes config, auth setup and a smoke spec from templates; installs exact pins; runs the suite and expects green.
---

# Playwright setup (Codex)

The procedure, decisions, conventions and templates are shared with the Claude runtime and are installed next to this file:

- Procedure: `references/procedure.md` (the Claude skill body; ignore its frontmatter, and map `.claude/skills/<name>/` to `.agents/skills/<name>/`, `.claude/rules/` to `docs/agent-rules/`).
- Decisions and the template token table: `references/decisions.md`. Conventions: `references/conventions.md`. Accessibility: `references/a11y.md`. CI: `references/ci.md`. Boundary with the DevTools pass: `references/devtools-boundary.md`.
- Templates: `templates/*.tmpl`.
- Project facts: `docs/agent-knowledge/engineering/browser-testing-profile.md`, section 13 (and 4 for the latches).

## Codex differences

- The parent runs this skill. Delegate only reading to `code-digester` and a final review to `code-reviewer`; a writer brief follows `docs/agent-rules/worktree-agent-dispatch.md`.
- Playwright's current docs are fetched with the project's documentation tool, not recalled from memory, before a config is written for a version just installed.
- A Codex sandbox may block installing browsers or starting a server: request the escalation for `npx playwright install --with-deps` and the suite run, and say so in the report.
