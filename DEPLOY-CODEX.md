# Deploy the local-workflow kit into a project (Codex)

**This is a run-once bootstrap runbook.** It installs the Codex skill, the nine house custom agents and the Codex rule twins, plus the optional browser-testing layer (Step 2b) when the project renders a web UI. It does not replace or modify the Claude install; run `DEPLOY.md` too if the project uses both runtimes. Whoever runs it deletes the kit folder at the end.

## What gets installed where

| Kit path | Installs to | Notes |
|---|---|---|
| `codex/skills/local-workflow/` | `.agents/skills/local-workflow/` | `SKILL.md` (kickoff, router, Project routing table, delegation, review, finish), `agents/openai.yaml`, `references/` with the kickoff, the brief contract, principles, review gate, the knowledge-proposals procedure, a single `playbooks.md` and the authoring guides, and `scripts/check-glossary.py`. |
| `codex/agents/*.toml` | `.codex/agents/` | The nine house agents. Tiers are in each TOML and in `references/subagent-best-practices.md` § Roster policy. |
| `codex/agent-rules/` | `docs/agent-rules/` | `INDEX.md` plus the Codex twins of the three Claude rules. Codex agents read these explicitly. |
| `knowledge/` | `docs/agent-knowledge/` | Shared with the Claude install, including `PROPOSALS.md` (the proposals inbox) and the project glossary. Skip it if `DEPLOY.md` already installed it. |
| `codex/glossary/workflow.md` | `docs/agent-knowledge/glossary/workflow.md` | Only for a Codex-only install: the glossary's workflow area, pointing at the Codex files. |
| `browser/` *(optional)* | `.agents/skills/devtools-test/`, `.agents/skills/playwright-setup/`, `.codex/agents/browser-tester.toml`, `docs/agent-knowledge/`, the Codex MCP config | Browser-testing layer. The shared references are copied next to each Codex skill. See Step 2b and `browser/README.md`. |

There is no `.codex/agent-memory/` and no run-ledger directory. Per-agent memory is retired: agents propose knowledge-note updates, the parent files each one in `docs/agent-knowledge/PROPOSALS.md` by hand (Codex has no capture hook), and then applies, rejects or defers it. Multi-phase runs keep their state in `docs/runs/<YYYY-MM-DD-slug>/` (see `references/playbooks.md`).

## Step 0: inspect and choose a path

Inspect `git status`, the source-file count, the current `AGENTS.md`, and any existing `.agents/skills`, `.codex/agents` and `docs/agent-rules`. Confirm whether the target is:

- **Greenfield:** install the nine house agents only.
- **Existing project:** install the house agents, then add domain experts for stable subsystems that have canonical guidance and code.

Never overwrite an existing skill, agent or rule silently. Back it up, merge deliberately, or stop.

Ask once, too (skip it if `DEPLOY.md` already asked): **"Does this project render a web UI? Install the optional browser-testing layer (Chrome DevTools MCP pass plus Playwright setup)?"** Quick signals: `package.json` dependencies such as react, vue, svelte, next, nuxt, vite or angular, or HTML templates. It needs Chrome 149 or newer and Node `^20.19 || ^22.12 || >=23`. Say no for API-only, CLI and library projects.

## Step 1: verify models

The TOMLs carry these tiers:

| Agents | `model` / `model_reasoning_effort` |
|---|---|
| `code-digester`, `research-specialist`, `skill-auditor`, `localworkflow-sync`, `bulk-editor`, domain experts | `gpt-6-luna` / `max` |
| `code-developer` | `gpt-6-sol` / `medium` |
| `code-reviewer`, `adversarial-reviewer` | `gpt-6-sol` / `high` |
| `deep-analyst` | `gpt-6-astra` / `high` |
| `browser-tester` (optional browser layer) | `gpt-6-luna` / `max` |

Confirm every slug is available in the installer's Codex model registry. If one is not, stop and ask the user for a replacement; do not silently inherit or substitute. When you change a tier, update the TOML, the Roster policy table in `references/subagent-best-practices.md` and the tier sentence in `SKILL.md` § Delegate deliberately. Codex tiers diverge from the Claude roster on purpose; don't mirror them.

## Step 2: copy the baseline

From the target project root:

```bash
mkdir -p .agents/skills .codex/agents docs/agent-rules docs/agent-knowledge
cp -R claude-local-workflow/codex/skills/local-workflow .agents/skills/
cp claude-local-workflow/codex/agents/*.toml .codex/agents/
cp claude-local-workflow/codex/agent-rules/*.md docs/agent-rules/
# only if DEPLOY.md did not already install it:
cp -R claude-local-workflow/knowledge/. docs/agent-knowledge/
# only for a Codex-only install (no .claude/ folder):
cp claude-local-workflow/codex/glossary/workflow.md docs/agent-knowledge/glossary/workflow.md
```

When the project already has a glossary or an inbox with entries, keep them: copy the knowledge folder with `cp -Rn` (some platforms exit non-zero when it skips a file, so check the result with `ls`). Skip the `workflow.md` line only when `docs/agent-knowledge/glossary/workflow.md` was there before that copy. Otherwise run it, or the glossary check in Step 5 fails on the Claude paths.

## Step 2b: optional browser-testing layer

Only if the user said yes in Step 0. From the target project root:

```bash
B=claude-local-workflow/browser
mkdir -p .agents/skills .codex/agents docs/agent-knowledge
cp -R $B/codex/skills/devtools-test $B/codex/skills/playwright-setup .agents/skills/
mkdir -p .agents/skills/devtools-test/references .agents/skills/playwright-setup/references .agents/skills/playwright-setup/templates
cp $B/skills/devtools-test/references/*.md .agents/skills/devtools-test/references/
cp $B/skills/devtools-test/SKILL.md .agents/skills/devtools-test/references/procedure.md
cp $B/skills/playwright-setup/references/*.md .agents/skills/playwright-setup/references/
cp $B/skills/playwright-setup/SKILL.md .agents/skills/playwright-setup/references/procedure.md
cp $B/skills/playwright-setup/templates/* .agents/skills/playwright-setup/templates/
cp $B/codex/agents/browser-tester.toml .codex/agents/
# only if DEPLOY.md did not already install it; -n keeps every file that exists, including the project's profile
cp -Rn $B/knowledge/. docs/agent-knowledge/
```

The Claude `SKILL.md` becomes `references/procedure.md` so a Codex-only project has the full procedure; each Codex `SKILL.md` points at it and explains the path mapping. Then apply `claude-local-workflow/browser/install-edits.md`, edits E22 to E29 (and E30 to E32 if `DEPLOY.md` did not already apply them). Each edit replaces one verbatim string and stops on a mismatch, except that an edit whose **New** text is already present is skipped (a re-run). Also follow the "Not edits" notes at the top of that file (the `.dockerignore` sentence).

## Step 3: external-tool boundaries (recommended; required when Step 2b ran)

The TOMLs restrict web and MCP use by instruction only: readers and writers are told not to use web or external tools, and `research-specialist` is the only research tier. Codex has no universal per-agent allowlist for every hosted tool or connector. To harden this (when Step 2b ran, do at least item 0 and the `devtools-local` part of items 2 and 3, because a Codex agent without a disabled table may reach the server):

0. **Required when Step 2b ran.** Add the `devtools-local` server first, so the listing below includes it and every other agent gets it disabled. Merge `claude-local-workflow/browser/codex/mcp/config-snippet.toml` into the Codex config that holds the project's MCP servers, with the port in the `--allowed-url-pattern` entry replaced by the app's port (or left for `/devtools-test setup`). Codex does not read `.mcp.json`. Whether a project-scoped config is read depends on the Codex version, so confirm with `codex mcp list`. Editing a user-level config changes the user's machine: ask first.
1. List the effective user, project and plugin MCP servers.
2. In each non-research agent TOML, append one disabled table per effective server at the **end** of the file (keys after a table header belong to that table). Keep the non-secret transport fields, because Codex validates disabled entries too:

   ```toml
   [mcp_servers."stdio-server"]
   command = "server-command"
   args = ["arg-one"]
   enabled = false
   ```

   Never copy literal tokens, secret headers or secret environment values into the repository.
3. Leave `research-specialist` with the research sources it needs, except that when Step 2b ran it still gets the disabled `devtools-local` table: only `browser-tester` may drive that server. Leave `browser-tester.toml` without a disabled `devtools-local` table (it needs that server); it still gets a disabled table for every other server. Do the same for any domain expert added later: every agent except `browser-tester` carries the disabled `devtools-local` table.
4. Repeat this step when the project's MCP configuration changes.

## Step 4: fill the placeholders

- `.agents/skills/local-workflow/SKILL.md` § Project routing: point each domain at its `AGENTS.md`, project skills and installed expert. Keep it an index, not a copy of the domain rules. A greenfield project lists only stable project-wide guidance.
- `<your typecheck>`, `<your lint>`, `<your unit tests>` in the skill: the project's real commands.
- **Standing invariants, in one place.** Add a `## Standing invariants` section to the root `AGENTS.md`, one line per invariant: the handful that must hold on every change. The three agent TOMLs and the review gate point to it and hold no copy. If the project also runs Claude Code with a `CLAUDE.md`, that file starts with `@AGENTS.md` so both runtimes read the same list.
- `grep -rn '<your ' .agents .codex docs/agent-rules docs/agent-knowledge` lists what is left. If Step 2b ran, the browser-testing profile's slots are expected to remain until `devtools-test setup` fills them.
- **Seed the glossary** (existing projects): start the skill with "Seed the project glossary. For each area of the project, list its own names, the engineering terms it relies on, the words its screens and messages use, and the pairs that are easy to confuse." One reader per area returns the terms with `path:line`; the parent condenses each report into `docs/agent-knowledge/glossary/<area>.md`, adds the area's row and Phrasebook lines to `docs/agent-knowledge/glossary.md`, and has a different reader check each area file against the code. Skip this if the Claude install already seeded it. A greenfield project keeps the workflow area and lets the glossary grow at each kickoff.
- **Domain experts** (existing projects): follow `references/domain-expert-template.md`, add the TOML under `.codex/agents/<prj>-<domain>-expert.toml`, and add its Project routing row, its Roster policy row and its note under `docs/agent-knowledge/domain/`.

## Step 5: validate and restart

1. Run the official skill validator on `.agents/skills/local-workflow` (and on `.agents/skills/devtools-test` and `.agents/skills/playwright-setup` if Step 2b ran).
2. Parse every `.codex/agents/*.toml` and check the required fields (`name`, `description`, `developer_instructions`), names, models, effort and sandbox (`read-only` for readers, reviewers and `browser-tester`, `workspace-write` for `code-developer` and `bulk-editor`). With Step 2b, `codex mcp list` must show `devtools-local`.
3. Run an ephemeral fresh session with `--strict-config`; plain TOML parsing cannot detect an incomplete MCP transport definition.
4. Run `git diff --check` and confirm only intended files changed. Run `python3 .agents/skills/local-workflow/scripts/check-glossary.py .`; it must end with `problems: 0`.
5. Start a fresh Codex session so the project custom agents are discovered.
6. Smoke-test one reader, `research-specialist` against `docs/agent-knowledge/research/`, one writer in a disposable fixture, `code-reviewer` on a small delta, and any domain expert. With Step 2b, run `devtools-test setup`; a live MCP connection is made at session start, so a server added to the config is invisible until the session restarts, and `browser-tester` returns BLOCKED until then.
7. Negative-test a read-only mutation attempt and a non-research external-tool attempt. With Step 2b, also ask a `research-specialist` dispatch to list the `devtools-local` tools: it must not see them (its disabled table), while `browser-tester` must.

## Optional SessionStart reminder

Codex supports project `SessionStart` hooks, but project hooks need a trust review and changed hooks are skipped until trusted. Add one only if the project wants a persistent reminder, for example:

```text
local-workflow: kick off first (plain summary, glossary in docs/agent-knowledge/glossary.md), then route to a playbook; the parent owns scope, decisions and the final answer; brief bounded agents; review every code-changing wave; shared knowledge in docs/agent-knowledge (agents propose, file each proposal in PROPOSALS.md, dispose of every one)
```

Don't disable the project's whole hook feature just to avoid a trust prompt.

The hooks in `hooks/` are Claude Code hooks. The proposals inbox has no Codex hook: the parent files each proposal by hand (`references/knowledge-proposals.md`). The git guard is a `PreToolUse` hook. In Codex the same ban (no stash, restore, reset or `checkout --` in a shared tree) stays instruction-only, through `docs/agent-rules/worktree-agent-dispatch.md`.

## Cleanup

```
rm -rf claude-local-workflow
```

Nothing installed depends on the kit folder.
