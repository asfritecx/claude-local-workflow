# Optional browser-testing layer

Two skills, one agent and a few knowledge notes that let a project's agents set up **Playwright** and the **Chrome DevTools MCP** quickly and use them the same way every time. It is optional: the installers ask in Step 0 and copy it only for projects that render a web UI. Everything lives under `browser/`, so the `agents/*.md` and `codex/agents/*.toml` globs never install it by accident.

## What it gives a project

| Piece | What it does |
|---|---|
| `devtools-test` skill | `setup` fills the project's browser-testing profile and proves the MCP server works. `run` drives the running local app in a real Chrome and returns PASS, ISSUES or BLOCKED per check group (console and CSP, network origins, headers, storage, mobile emulation, Lighthouse, session lifecycle, and more) with verbatim evidence. |
| `playwright-setup` skill | `setup` detects the project, walks six decisions with the owner, installs exact pins, writes a config, an auth setup project, a smoke spec and a CI job from templates, and runs the suite to green. It does not write feature specs. |
| `browser-tester` agent | A read-only house agent that runs the `devtools-test` groups. It is the only reader with an MCP tool, pinned to exactly `mcp__devtools-local`. |
| Chrome DevTools MCP entry | A pinned `devtools-local` server (isolated profile, usage statistics and CrUX off, exact-origin URL allowlist), for Claude Code (`.mcp.json`) and Codex (its own config). |
| Browser-testing profile | One project-owned file, `docs/agent-knowledge/engineering/browser-testing-profile.md`. The skills never change per project; every project fact (origins, launcher, session strategy, routes, headers, storage, limiters, never-activate controls) lives here. |
| Research and lessons | The tool and flag facts for the pinned MCP release, Playwright behaviors that bite, a launcher contract with an adaptation recipe, and the recorded session lessons. |

The two tools answer different questions. **DevTools finds, Playwright pins:** a DevTools pass finds what a script would not think to ask in real Chrome, and a finding that can be asserted becomes a regression spec. Neither replaces the other.

## When to install it

Install it when the project serves a web UI that agents will change. Skip it for API-only, CLI and library projects. A project that installs it later runs the same steps at any time.

## Prerequisites

- Chrome 149 or newer on the machine that runs the passes (the URL allowlist flags need it).
- Node `^20.19 || ^22.12 || >=23` and `npx`.
- `jq`, for merging the settings snippet, as the git guard installer already assumes.
- For Codex, a Codex build that can start a stdio MCP server. Whether it reads a project-scoped config is unconfirmed; `codex mcp list` shows what it loaded.

## Quick start for an agent in a new project

1. Run Step 6b of `DEPLOY.md` (Claude Code) and, when the project also uses Codex, the browser part of `DEPLOY-CODEX.md`. Both copy the files, merge the MCP entry, apply `install-edits.md` and tell the owner to approve the server and restart.
2. After the restart, run `/devtools-test setup`. It fills the profile with the owner, checks Chrome and Node, writes the allowlist, plans a launcher from `references/launcher-contract.md` if the project has none, and runs a five-step smoke test (tools found, off-origin refused, app origin allowed, `browser-tester` sees the tools, least-privilege probes).
3. If the project has no Playwright suite, run `/playwright-setup`. It stops with a green smoke run, a documented set of decisions and a CI job.
4. From then on: `/devtools-test run` after a rendered-UI change, and one Playwright spec per finding that can be asserted.

## Design rules

- **One generic skill, one project-owned profile.** `devtools-test run` is BLOCKED while any unfilled slot remains in the profile, so an agent never tests against guessed facts.
- **Server key `devtools-local`.** A same-named user-scope server can answer instead of the pinned one. The first browser action of every run proves the pinned server is the one answering (an external origin must be refused).
- **No launcher code.** The kit ships the launcher contract and an adaptation recipe, not a program. A project writes its own launcher in its own language.
- **Two-phase session handoff.** The first dispatch has no session and no secret. The second carries them only after the server proof passes.
- **Synthetic data only.** The pass runs against an isolated copy and a disposable store behind latches, and the allowlist admits only the app's exact port. Nothing in this layer is meant to touch real data; the launcher contract says what a launcher must prove for that to hold (a positive marker only the disposable store carries, an allowlist of one for the store's name and port, a fresh `HOME`), and a project that skips it has not met the claim.
- **Least privilege is enforced in files, not only described.** The settings snippet denies the three unused tools, `browser-tester` denies the two user-scope browser servers, and `research-specialist` is denied this server by an install edit. Setup step 7.5 verifies those denials on the running install; until it has run they are inferred from the documentation. Residual: a built-in agent with no `tools:` pin (for example `general-purpose`) can reach the server, and on Codex the unused-tool ban is prose only.
- **No secrets in files.** Credentials reach the agent only through the dispatch brief or the inherited environment.

## Files

| Kit path | Installs to |
|---|---|
| `agents/browser-tester.md` | `.claude/agents/browser-tester.md` |
| `skills/devtools-test/SKILL.md` | `.claude/skills/devtools-test/SKILL.md` |
| `skills/devtools-test/references/checks.md` | `.claude/skills/devtools-test/references/checks.md` |
| `skills/devtools-test/references/launcher-contract.md` | `.claude/skills/devtools-test/references/launcher-contract.md` |
| `skills/devtools-test/references/session-quirks.md` | `.claude/skills/devtools-test/references/session-quirks.md` |
| `skills/playwright-setup/SKILL.md` | `.claude/skills/playwright-setup/SKILL.md` |
| `skills/playwright-setup/references/a11y.md` | `.claude/skills/playwright-setup/references/a11y.md` |
| `skills/playwright-setup/references/ci.md` | `.claude/skills/playwright-setup/references/ci.md` |
| `skills/playwright-setup/references/conventions.md` | `.claude/skills/playwright-setup/references/conventions.md` |
| `skills/playwright-setup/references/decisions.md` | `.claude/skills/playwright-setup/references/decisions.md` |
| `skills/playwright-setup/references/devtools-boundary.md` | `.claude/skills/playwright-setup/references/devtools-boundary.md` |
| `skills/playwright-setup/templates/auth.setup.ts.tmpl` | `.claude/skills/playwright-setup/templates/auth.setup.ts.tmpl` |
| `skills/playwright-setup/templates/ci.yml.tmpl` | `.claude/skills/playwright-setup/templates/ci.yml.tmpl` |
| `skills/playwright-setup/templates/playwright.config.ts.tmpl` | `.claude/skills/playwright-setup/templates/playwright.config.ts.tmpl` |
| `skills/playwright-setup/templates/smoke.spec.ts.tmpl` | `.claude/skills/playwright-setup/templates/smoke.spec.ts.tmpl` |
| `knowledge/engineering/browser-testing-profile.md` | `docs/agent-knowledge/engineering/browser-testing-profile.md` |
| `knowledge/engineering/ui-and-browser-testing.md` | `docs/agent-knowledge/engineering/ui-and-browser-testing.md` |
| `knowledge/research/chrome-devtools-mcp.md` | `docs/agent-knowledge/research/chrome-devtools-mcp.md` |
| `knowledge/research/playwright-behaviors.md` | `docs/agent-knowledge/research/playwright-behaviors.md` |
| `mcp/mcp.json.snippet` | merged into the project root `.mcp.json` (never overwrite) |
| `mcp/settings-snippet.json` | merged into `.claude/settings.json` under `permissions.allow` |
| `codex/agents/browser-tester.toml` | `.codex/agents/browser-tester.toml` |
| `codex/skills/devtools-test/SKILL.md` | `.agents/skills/devtools-test/SKILL.md` |
| `codex/skills/devtools-test/agents/openai.yaml` | `.agents/skills/devtools-test/agents/openai.yaml` |
| `codex/skills/playwright-setup/SKILL.md` | `.agents/skills/playwright-setup/SKILL.md` |
| `codex/skills/playwright-setup/agents/openai.yaml` | `.agents/skills/playwright-setup/agents/openai.yaml` |
| `codex/mcp/config-snippet.toml` | merged into the Codex config as `[mcp_servers.devtools-local]` |
| `install-edits.md` | not installed; the verbatim edits the installers apply to existing kit files |
| `README.md` | not installed (this file) |
| `PROVENANCE.md` | not installed; sources, versions, dates and known follow-ups |

The Codex install also copies the shared references next to each Codex skill, so a Codex-only project works: `skills/devtools-test/references/*` to `.agents/skills/devtools-test/references/`, with the Claude `skills/devtools-test/SKILL.md` as `.agents/skills/devtools-test/references/procedure.md`, and the same for `playwright-setup` (plus its `templates/`).

## Not covered

- No runnable launcher: the contract and recipe are documentation.
- Host Chrome only: no Firefox or WebKit evidence from `devtools-test`, and no physical-device, installed-PWA or screen-reader acceptance.
- Whether a subagent sees the MCP tools through `ToolSearch` rests on downstream observation, not on the documentation. If `browser-tester` cannot see them, the main thread runs the catalog (`SKILL.md` says how).
- A Codex project-scoped MCP config is unconfirmed.

## Validating the kit

`bash tools/validate-kit.sh` (a wrapper around `tools/validate-kit.py`) checks this layer hermetically: JSON and TOML validity, the single MCP pin and allowlist, agent tools and frontmatter, links, the `install-edits.md` anchors, the jq merge commands, Claude and Codex twins, template tokens, and negative cases that break a copy of the kit. `--e2e` adds a network run that scaffolds a throwaway app and expects the Playwright templates to go green. `PROVENANCE.md` records where the content came from and what is still open.
