# Install edits for the optional browser layer

Kit-only file: `DEPLOY.md` and `DEPLOY-CODEX.md` apply it, then the kit folder is deleted. Nothing installed refers to it.

The browser layer adds files (skills, an agent, knowledge notes, MCP entries) and also changes a handful of existing kit files, so a project that never installs the layer keeps text that does not mention it. Each edit below replaces one verbatim **Old** string with its **New** string in one file.

## How to apply

1. Apply the Claude edits (E01 to E21) and the knowledge edits (E30 to E32) only after the matching files are installed. Apply the Codex edits (E22 to E29) only when the Codex mirror is installed.
2. For each edit, open the installed file and first check whether **New** is already present verbatim. If it is, an earlier run applied it: skip it and say so. Most **New** strings contain their **Old** string, so Old still matches after the edit; never apply such an edit twice.
3. Otherwise check that **Old** occurs exactly once and replace it with **New**. Strings are matched exactly, including backticks, indentation and the trailing punctuation shown. If **Old** occurs zero times or more than once, stop and report that edit. Do not guess an alternative anchor: the project edited that text, or the kit moved on. A `bulk-editor` pass fits this job.
4. Apply the edits before replacing `<your ...>` placeholders. No **Old** string contains one, and the **New** strings add none.
5. The heading of each edit gives the kit path (what `tools/validate-kit.sh` checks) and the installed path (what you edit), separated by an arrow.

Not edits, but part of the same install:

- If the project has a `.dockerignore` and the project builds an image from the repository root, add `.agents`, `.codex` and `.mcp.json` to it when they are present, so the browser layer's files stay out of images. Skip this when there is no `.dockerignore`; never create one.
- The Playwright skill adds `.gitignore` entries itself. Do not add them here.

## Claude runtime

## E01 `rules/agents-roster.md` → `.claude/rules/agents-roster.md`

Old:

~~~text
| `bulk-editor` | `opus` | `low` |
~~~

New:

~~~text
| `bulk-editor` | `opus` | `low` |
| `browser-tester` (optional browser layer) | `sonnet` | `high` |
~~~

## E02 `rules/agents-roster.md` → `.claude/rules/agents-roster.md`

Old:

~~~text
That gives no Write/Edit, no web tools, no `Agent`, and no MCP server added later.
~~~

New:

~~~text
That gives no Write/Edit, no web tools, no `Agent`, and no MCP server added later (the one exception is `browser-tester`, below).
~~~

## E03 `rules/agents-roster.md` → `.claude/rules/agents-roster.md`

Old:

~~~text
- **`research-specialist`** is the only web tier.
~~~

New:

~~~text
- **`browser-tester`** is the only tool-extended reader, pinned to exactly `mcp__devtools-local`, the project's Chrome DevTools MCP server (`.mcp.json`). It is read-only toward the repository, has no web tools and no `Agent`, and drives only the throwaway local stack the main thread started. Never widen the entry to a wildcard and never add a second server to its `tools:`.
- **`research-specialist`** is the only web tier.
~~~

## E04 `rules/agents-roster.md` → `.claude/rules/agents-roster.md`

Old:

~~~text
- the Codex mirror `.codex/agents/<name>.toml`, for shared facts only (see below).
~~~

New:

~~~text
- `.mcp.json` and the `mcp__devtools-local` entry in `.claude/settings.json`, when `browser-tester`'s MCP access changes;
- the Codex mirror `.codex/agents/<name>.toml`, for shared facts only (see below).
~~~

## E05 `skills/local-workflow/SKILL.md` → `.claude/skills/local-workflow/SKILL.md`

Old:

~~~text
| Local workflow, agent sync | `local-workflow` and its references. Dispatch **`localworkflow-sync`**. |
~~~

New:

~~~text
| Local workflow, agent sync | `local-workflow` and its references. Dispatch **`localworkflow-sync`**. |
| Rendered UI, live-browser pass, Playwright suite | `.claude/skills/devtools-test/SKILL.md` and `.claude/skills/playwright-setup/SKILL.md`. Dispatch **`browser-tester`** for a live pass. |
~~~

## E06 `skills/local-workflow/SKILL.md` → `.claude/skills/local-workflow/SKILL.md`

Old:

~~~text
| **`adversarial-reviewer`** | read-only | A design challenge when a change embodies a material design choice. |
~~~

New:

~~~text
| **`adversarial-reviewer`** | read-only | A design challenge when a change embodies a material design choice. |
| **`browser-tester`** | read-only; adds one MCP server | Live-browser verification of a rendered-UI, PWA, header, cookie or client-storage change against a throwaway local stack the main thread starts. Returns PASS, ISSUES or BLOCKED per check group and proposes Playwright regression specs. |
~~~

## E07 `skills/local-workflow/SKILL.md` → `.claude/skills/local-workflow/SKILL.md`

Old:

~~~text
  - Prefer a runnable check over prose.
~~~

New:

~~~text
  - Prefer a runnable check over prose.
  - A rendered-UI change gets a `devtools-test` pass through `browser-tester`, plus a Playwright spec for any finding that can be asserted (DevTools finds, Playwright pins). Neither replaces the other. Claim `live-ui-verified` only for what the pass actually ran.
~~~

## E08 `skills/local-workflow/SKILL.md` → `.claude/skills/local-workflow/SKILL.md`

Old:

~~~text
- **`.claude/skills/house-agent-contract/SKILL.md`:** re-check `references/brief-contract.md` and `references/domain-expert-template.md` when it changes.
~~~

New:

~~~text
- **`.claude/skills/house-agent-contract/SKILL.md`:** re-check `references/brief-contract.md` and `references/domain-expert-template.md` when it changes.
- **`.claude/skills/devtools-test/`, `.claude/skills/playwright-setup/` and `browser-tester`:** the project's facts live only in `docs/agent-knowledge/engineering/browser-testing-profile.md`. Re-check that file when an origin, route, header, storage key or limiter changes, and `.mcp.json` when a port or the pinned `chrome-devtools-mcp` version changes.
~~~

## E09 `skills/house-agent-contract/SKILL.md` → `.claude/skills/house-agent-contract/SKILL.md`

Old:

~~~text
skill-auditor, any <prj>-<domain>-expert) via their skills frontmatter.
~~~

New:

~~~text
skill-auditor, browser-tester, any <prj>-<domain>-expert) via their skills frontmatter.
~~~

## E10 `skills/house-agent-contract/SKILL.md` → `.claude/skills/house-agent-contract/SKILL.md`

Old:

~~~text
If a task seems to need a change, describe the change instead of making it.
~~~

New:

~~~text
If a task seems to need a change, describe the change instead of making it. One documented exception: `browser-tester` may drive the project's running local synthetic stack in a browser (creating, changing and deleting synthetic data in that throwaway run only) and may write screenshots, traces and reports under the OS temp directory. Its body states both. It never edits the repository.
~~~

## E11 `agents/localworkflow-sync.md` → `.claude/agents/localworkflow-sync.md`

Old:

~~~text
and the git-guard hook (`.claude/hooks/git-guard.sh`, `.claude/hooks/git-guard.py`) where installed.
~~~

New:

~~~text
and the git-guard hook (`.claude/hooks/git-guard.sh`, `.claude/hooks/git-guard.py`) where installed. Where the browser layer is installed: `.claude/agents/browser-tester.md`, `.claude/skills/devtools-test/**`, `.claude/skills/playwright-setup/**`, `.mcp.json` and the `mcp__devtools-local` entry in `.claude/settings.json`.
~~~

## E12 `agents/localworkflow-sync.md` → `.claude/agents/localworkflow-sync.md`

Old:

~~~text
- **Codex mirror:** `.codex/agents/*.toml`, `.agents/skills/local-workflow/**`, and `docs/agent-rules/**` (including `docs/agent-rules/INDEX.md`).
~~~

New:

~~~text
- **Codex mirror:** `.codex/agents/*.toml`, `.agents/skills/local-workflow/**`, and `docs/agent-rules/**` (including `docs/agent-rules/INDEX.md`). Where the browser layer is installed: `.agents/skills/devtools-test/**`, `.agents/skills/playwright-setup/**` and the Codex `devtools-local` MCP entry (in the Codex config, not `.mcp.json`).
~~~

## E13 `agents/localworkflow-sync.md` → `.claude/agents/localworkflow-sync.md`

Old:

~~~text
no reader writes a knowledge note.
~~~

New:

~~~text
no reader writes a knowledge note. `browser-tester` is the one tool-extended reader: its `tools:` equals the reader pin plus exactly `mcp__devtools-local` (no wildcard, no second server), its `disallowedTools` names exactly the two user-scope browser servers, it lists `house-agent-contract` and `devtools-test` in `skills:`, every agent without a `tools:` pin (for example `research-specialist`) denies `mcp__devtools-local` in its `disallowedTools`, `.claude/settings.json` allows `mcp__devtools-local` and denies its `upload_file`, `drag` and `take_heapsnapshot` tools, and `.mcp.json` pins `chrome-devtools-mcp` to one exact version with `--isolated`, `--no-usage-statistics`, `--no-performance-crux` and exact-origin `--allowed-url-pattern` entries.
~~~

## E14 `skills/local-workflow/references/adding-a-subagent.md` → `.claude/skills/local-workflow/references/adding-a-subagent.md`

Old:

~~~text
Copy `.claude/agents/code-digester.md`'s frontmatter.
~~~

New:

~~~text
Copy `.claude/agents/code-digester.md`'s frontmatter. The one tool-extended reader is `browser-tester` (optional browser layer): the reader pin plus exactly `mcp__devtools-local`. Copy its frontmatter for any other reader that needs a single MCP server, name that server explicitly (never a wildcard) and record the exception in the roster rule's Boundaries.
~~~

## E15 `skills/local-workflow/references/subagent-best-practices.md` → `.claude/skills/local-workflow/references/subagent-best-practices.md`

Old:

~~~text
An allowlist fails closed.
~~~

New:

~~~text
An allowlist fails closed. The one tool-extended reader, `browser-tester`, names its single MCP server explicitly (`mcp__devtools-local`), so a server added later is still out.
~~~

## E16 `skills/local-workflow/references/brief-contract.md` → `.claude/skills/local-workflow/references/brief-contract.md`

Old:

~~~text
a UI change is checked in a browser (a browser-automation tool or Playwright)
~~~

New:

~~~text
a UI change is checked in a browser (the `devtools-test` pass through `browser-tester` for a live pass, a Playwright spec for a repeatable assertion)
~~~

## E17 `skills/local-workflow/references/playbooks/feature.md` → `.claude/skills/local-workflow/references/playbooks/feature.md`

Old:

~~~text
   - UI: the browser, via a browser-automation tool or Playwright, including
~~~

New:

~~~text
   - UI: the browser, via the `devtools-test` pass (`browser-tester`) and, for any finding that can be asserted, a Playwright spec (`playwright-setup`), including
~~~

## E18 `skills/local-workflow/references/playbooks/bug-fix.md` → `.claude/skills/local-workflow/references/playbooks/bug-fix.md`

Old:

~~~text
   - Get a failing command, test or UI path. Record it verbatim.
~~~

New:

~~~text
   - Get a failing command, test or UI path. Record it verbatim. For a UI path, reproduce it with `browser-tester` (real Chrome) or a Playwright spec, and turn the reproduction into the regression test.
~~~

## E19 `agents/research-specialist.md` → `.claude/agents/research-specialist.md`

Old:

~~~text
color: indigo
disallowedTools: Write, Edit, NotebookEdit, Agent
---
~~~

New:

~~~text
color: indigo
disallowedTools: Write, Edit, NotebookEdit, Agent, mcp__devtools-local
---
~~~

## E20 `rules/agents-roster.md` → `.claude/rules/agents-roster.md`

Old:

~~~text
Its `disallowedTools` is `Write, Edit, NotebookEdit, Agent`, and it keeps its web tools.
~~~

New:

~~~text
Its `disallowedTools` is `Write, Edit, NotebookEdit, Agent` plus `mcp__devtools-local` (it has no `tools:` pin, so it would otherwise inherit the browser server and could drive a session), and it keeps its web tools.
~~~

## E21 `agents/research-specialist.md` → `.claude/agents/research-specialist.md`

Old:

~~~text
(`disallowedTools: Write, Edit, NotebookEdit, Agent`)
~~~

New:

~~~text
(`disallowedTools: Write, Edit, NotebookEdit, Agent, mcp__devtools-local`)
~~~

## Codex runtime

## E22 `codex/agent-rules/agents-roster.md` → `docs/agent-rules/agents-roster.md`

Old:

~~~text
  - ".agents/skills/local-workflow/**"
~~~

New:

~~~text
  - ".agents/skills/local-workflow/**"
  - ".agents/skills/devtools-test/**"
  - ".agents/skills/playwright-setup/**"
~~~

## E23 `codex/agent-rules/agents-roster.md` → `docs/agent-rules/agents-roster.md`

Old:

~~~text
- **Writers** (`workspace-write`): `code-developer` and `bulk-editor`
~~~

New:

~~~text
- **Browser tier** (optional browser layer): `browser-tester` is read-only toward the repository and is the only role that uses the `devtools-local` MCP server (`[mcp_servers.devtools-local]` in the Codex config), launched with an isolated profile, usage statistics and CrUX off, and an exact-origin allowlist. It drives only the throwaway local synthetic stack the parent started.
- **Writers** (`workspace-write`): `code-developer` and `bulk-editor`
~~~

## E24 `codex/agent-rules/INDEX.md` → `docs/agent-rules/INDEX.md`

Old:

~~~text
| [agents-roster.md](agents-roster.md) | `.codex/agents/*.toml`; `.agents/skills/local-workflow/**` |
~~~

New:

~~~text
| [agents-roster.md](agents-roster.md) | `.codex/agents/*.toml`; `.agents/skills/local-workflow/**`; `.agents/skills/devtools-test/**`; `.agents/skills/playwright-setup/**` |
~~~

## E25 `codex/skills/local-workflow/SKILL.md` → `.agents/skills/local-workflow/SKILL.md`

Old:

~~~text
| Local workflow, agent sync | This skill and its references; dispatch `localworkflow-sync` |
~~~

New:

~~~text
| Local workflow, agent sync | This skill and its references; dispatch `localworkflow-sync` |
| Rendered UI, live-browser pass, Playwright suite | `.agents/skills/devtools-test/SKILL.md`, `.agents/skills/playwright-setup/SKILL.md`; dispatch `browser-tester` for a live pass |
~~~

## E26 `codex/skills/local-workflow/SKILL.md` → `.agents/skills/local-workflow/SKILL.md`

Old:

~~~text
and `bulk-editor` only for exact mechanical edits (Luna / max).
~~~

New:

~~~text
and `bulk-editor` only for exact mechanical edits (Luna / max). Route live-browser verification to `browser-tester` (Luna / max).
~~~

## E27 `codex/skills/local-workflow/references/subagent-best-practices.md` → `.agents/skills/local-workflow/references/subagent-best-practices.md`

Old:

~~~text
| `bulk-editor` | `gpt-6-luna` / max | Fully specified mechanical edits only. |
~~~

New:

~~~text
| `bulk-editor` | `gpt-6-luna` / max | Fully specified mechanical edits only. |
| `browser-tester` (optional browser layer) | `gpt-6-luna` / max | Read-only toward the repository. Drives the local synthetic stack in Chrome through the `devtools-local` MCP server. |
~~~

## E28 `codex/skills/local-workflow/references/brief-contract.md` → `.agents/skills/local-workflow/references/brief-contract.md`

Old:

~~~text
- a UI change is checked in a browser;
~~~

New:

~~~text
- a UI change is checked in a browser (the `devtools-test` pass through `browser-tester` for a live pass, a Playwright spec for a repeatable assertion);
~~~

## E29 `codex/skills/local-workflow/SKILL.md` → `.agents/skills/local-workflow/SKILL.md`

Old:

~~~text
A later edit voids the verdict, so rerun the affected checks and the review as needed.
~~~

New:

~~~text
A later edit voids the verdict, so rerun the affected checks and the review as needed.
6. A rendered-UI change also gets a `devtools-test` pass through `browser-tester`, plus a Playwright spec for any finding that can be asserted (DevTools finds, Playwright pins). Neither replaces the other. Claim `live-ui-verified` only for what the pass actually ran.
~~~

## Knowledge scaffold

## E30 `knowledge/INDEX.md` → `docs/agent-knowledge/INDEX.md`

Old:

~~~text
When you add a note, add its row to the matching README in the same pass
~~~

New:

~~~text
Browser layer (when installed): [engineering/browser-testing-profile.md](engineering/browser-testing-profile.md) holds the project's live-browser facts, and the Chrome DevTools MCP and Playwright research notes are listed in [research/README.md](research/README.md).

When you add a note, add its row to the matching README in the same pass
~~~

## E31 `knowledge/research/README.md` → `docs/agent-knowledge/research/README.md`

Old:

~~~text
- [Claude Code subagents, skills, hooks and workflows](claude-code-subagents.md)
~~~

New:

~~~text
- [Claude Code subagents, skills, hooks and workflows](claude-code-subagents.md)
- [Chrome DevTools MCP](chrome-devtools-mcp.md) — tool and flag facts, the URL allowlist and the privacy behavior of the pinned `chrome-devtools-mcp` release.
- [Playwright focus, disabled-state and scrollbar facts](playwright-behaviors.md) — `getAriaDisabled`, focus fixup and headless scrollbars in the pinned Playwright release.
~~~

## E32 `knowledge/engineering/README.md` → `docs/agent-knowledge/engineering/README.md`

Old:

~~~text
Obligations that must hold on every change belong in path-routed rules
~~~

New:

~~~text
- [browser-testing-profile.md](browser-testing-profile.md) — the project's own browser-testing facts (origins, launcher, session strategy, routes, headers, storage, limiters). Owned by the project; `devtools-test` is BLOCKED until it is filled.
- [ui-and-browser-testing.md](ui-and-browser-testing.md) — generic DevTools and Playwright lessons, with a section to append project findings.

Obligations that must hold on every change belong in path-routed rules
~~~
