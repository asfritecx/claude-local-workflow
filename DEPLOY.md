# Deploy the local-workflow kit into a project (Claude Code)

**This is a run-once bootstrap runbook. Whoever runs it (a human or an AI agent) deletes the whole `claude-local-workflow/` folder at the end (Cleanup).** For Codex, follow `DEPLOY-CODEX.md` instead or as well.

The kit installs the `local-workflow` skill, the shared `house-agent-contract` skill, nine house agents, five rules (three workflow rules plus `anthropic-best-practices.md` and `claude-md.md`) and a `docs/agent-knowledge/` scaffold into a project, with a proposals inbox, the hook that fills it, and a project glossary that every kickoff reads. The git guard hook and the browser-testing layer are optional. There are **two paths**: a greenfield repo needs only the baseline; an existing codebase also gets domain experts. If you are an AI agent running this, do Step 0, then that path's steps in order.

## What gets installed where

| Kit path | Installs to | Notes |
|---|---|---|
| `skills/local-workflow/` | `.claude/skills/local-workflow/` | Kickoff, router, contracts, roster; `references/` holds the kickoff, the brief contract, review gate, principles, the knowledge-proposals procedure and nine playbooks; `scripts/check-glossary.py` checks the glossary's paths. |
| `skills/house-agent-contract/` | `.claude/skills/house-agent-contract/` | Preloaded into every read-only agent via `skills:`. Not user-invocable. |
| `agents/*.md` | `.claude/agents/` | Nine house agents (see README roster). |
| `rules/*.md` | `.claude/rules/` | `agents-roster.md` is the only model/effort tier table. `anthropic-best-practices.md` loads on any `.claude/` file and sends the change to the current Anthropic docs page first. `claude-md.md` loads on `CLAUDE.md` and keeps it short. |
| `knowledge/` | `docs/agent-knowledge/` | Shared advisory notes that agents propose and the main thread applies. Replaces per-agent memory. Includes `PROPOSALS.md`, the proposals inbox, and the project glossary (`glossary.md` plus one file per area under `glossary/`). |
| `hooks/knowledge-proposal-capture.*`, `hooks/proposals-pending.sh`, `hooks/run-capture-tests.py` | `.claude/hooks/` | Knowledge-proposals inbox: files each agent's proposals in `docs/agent-knowledge/PROPOSALS.md` when it stops, and shows the pending count at session start. Needs `python3`. |
| `hooks/git-guard.*`, `hooks/run-guard-tests.sh`, `hooks/cases.txt` *(optional)* | `.claude/hooks/` | Git guard: blocks stash / restore / reset / `checkout --` and similar in a tree other agents share. |
| `browser/` *(optional)* | `.claude/skills/devtools-test/`, `.claude/skills/playwright-setup/`, `.claude/agents/browser-tester.md`, `docs/agent-knowledge/`, `.mcp.json`, `.claude/settings.json` (merged) | Browser-testing layer for projects with a web UI: Chrome DevTools MCP pass, Playwright setup, one project profile. See `browser/README.md`. |

README.md, LICENSE, `docs/`, `tools/` and `codex/` are not installed by this runbook.

---

## Step 0: pick the path

- Quick signals: `git log --oneline | head` (shallow or empty history suggests greenfield) and a count of source files.
- Confirm with the user: **"Is this a greenfield project (little or no code yet), or an existing codebase you want domain experts for?"**
- Ask once, too: **"Install the optional git guard hook?"** It needs `python3` (its test runner also needs `jq` and git 2.28 or newer) and blocks the listed git commands for you and every agent; you can still run them yourself with `! git …`.
- Ask once, too: **"Does this project render a web UI? Install the optional browser-testing layer (Chrome DevTools MCP pass plus Playwright setup)?"** Quick signals: `package.json` dependencies such as react, vue, svelte, next, nuxt, vite or angular, or HTML templates. It needs Chrome 149 or newer, Node `^20.19 || ^22.12 || >=23` and `jq`. Say no for API-only, CLI and library projects; it can be added later with Step 6b.

---

## Path A: greenfield (baseline only)

1. **Pre-flight.** `mkdir -p .claude/skills .claude/agents .claude/rules docs/agent-knowledge`. If any target file already exists (`.claude/skills/local-workflow/`, a same-named agent or rule, `docs/agent-knowledge/INDEX.md`, `docs/agent-knowledge/glossary.md`, `docs/agent-knowledge/PROPOSALS.md`), back it up or ask; the copies below overwrite.
2. **Install skills.** `cp -R claude-local-workflow/skills/local-workflow claude-local-workflow/skills/house-agent-contract .claude/skills/`
3. **Install agents.** `cp claude-local-workflow/agents/*.md .claude/agents/`
4. **Install rules.** `cp claude-local-workflow/rules/*.md .claude/rules/`
5. **Install the knowledge scaffold.** `cp -R claude-local-workflow/knowledge/. docs/agent-knowledge/`. When the project already has a glossary or an inbox with entries, keep them: use `cp -Rn` instead, then add what is new in the kit's `INDEX.md` by hand.
5b. **Install the knowledge-proposals inbox hook.**
   - `mkdir -p .claude/hooks && cp claude-local-workflow/hooks/knowledge-proposal-capture.sh claude-local-workflow/hooks/knowledge-proposal-capture.py claude-local-workflow/hooks/proposals-pending.sh claude-local-workflow/hooks/run-capture-tests.py .claude/hooks/`
   - Merge the three entries from `claude-local-workflow/hooks/proposals-settings-snippet.json` into `.claude/settings.json` under `hooks.SubagentStop`, `hooks.PostToolUse` and `hooks.SessionStart` (keep any existing entries).
   - Test it: `python3 .claude/hooks/run-capture-tests.py` must end with `all capture cases passed`.
   - It needs `python3`. Without it the hook does nothing, and the main thread files each proposal in `docs/agent-knowledge/PROPOSALS.md` by hand.
6. **Optional git guard.**
   - `mkdir -p .claude/hooks && cp claude-local-workflow/hooks/git-guard.sh claude-local-workflow/hooks/git-guard.py claude-local-workflow/hooks/run-guard-tests.sh claude-local-workflow/hooks/cases.txt .claude/hooks/`
   - Merge the entry from `claude-local-workflow/hooks/settings-snippet.json` into `.claude/settings.json` under `hooks.PreToolUse` (keep any existing entries).
   - Test it: `bash .claude/hooks/run-guard-tests.sh .claude/hooks/cases.txt` must end with `fail=0`.
6b. **Optional browser-testing layer** (only if the user said yes in Step 0).
   1. **Copy.** `cp -R claude-local-workflow/browser/skills/devtools-test claude-local-workflow/browser/skills/playwright-setup .claude/skills/`, then `cp claude-local-workflow/browser/agents/browser-tester.md .claude/agents/`, then `cp -Rn claude-local-workflow/browser/knowledge/. docs/agent-knowledge/`. The `-n` keeps every file that already exists, so a re-run never overwrites the project's own `browser-testing-profile.md` or a note it edited. Some platforms exit non-zero when `cp -n` skips a file; that is expected here, so check with `ls` instead of the exit code.
   2. **Merge the MCP server into `.mcp.json`.** Never overwrite an existing server, and keep an existing `devtools-local` entry as it is.
      - No `.mcp.json`: `cp claude-local-workflow/browser/mcp/mcp.json.snippet .mcp.json`
      - One exists: `jq -s '.[0] as $a | .[1] as $b | if (($a.mcpServers // {}) | has("devtools-local")) then $a else $a * $b end' .mcp.json claude-local-workflow/browser/mcp/mcp.json.snippet > .mcp.json.new && mv .mcp.json.new .mcp.json`
      - Either way, confirm the entry carries the privacy and allowlist flags (an entry that was already there is kept as it is, so it may lack them): `jq -e '.mcpServers["devtools-local"].args | index("--isolated") != null and index("--no-usage-statistics") != null and index("--no-performance-crux") != null and index("--allowed-url-pattern") != null' .mcp.json`. It must print `true`. If it prints `false`, stop and fix the entry by hand from `browser/mcp/mcp.json.snippet`.
   3. **Allow the server, and deny its three unused tools, in `.claude/settings.json`** (create `{}` first if absent; existing entries stay): `jq --slurpfile s claude-local-workflow/browser/mcp/settings-snippet.json '.permissions.allow = (((.permissions.allow // []) + $s[0].permissions.allow) | unique) | .permissions.deny = (((.permissions.deny // []) + $s[0].permissions.deny) | unique)' .claude/settings.json > .claude/settings.json.new && mv .claude/settings.json.new .claude/settings.json`. The allow rule covers the whole server and the agent's `tools:` pin does too, so the deny entries are what actually keep `upload_file`, `drag` and `take_heapsnapshot` out of reach.
   4. **Apply the edits.** Follow `claude-local-workflow/browser/install-edits.md`: E01 to E21 and E30 to E32 (E22 to E29 belong to `DEPLOY-CODEX.md`). Each edit replaces one verbatim string and stops on a mismatch, except that an edit whose **New** text is already present is skipped (a re-run); a `bulk-editor` pass works well. Also follow the "Not edits" notes at the top of that file (the `.dockerignore` sentence).
   5. **Allowlist port.** Ask the user for the port the app's throwaway run will serve on, and replace the placeholder `http://localhost:4310/*` in `.mcp.json` with its exact-port pattern before the restart. Do not leave `4310` unless the user confirms it is the app's port: a wrong port makes `/devtools-test setup` fail its smoke test only after a restart. Never use a wildcard port, and prefer a port other than the framework's default dev port (the owner's own dev server will want that one, and the allowlist must not admit it).
   6. **Check the JSON.** `jq . .mcp.json .claude/settings.json > /dev/null` must print nothing, and `jq -e '((.permissions.allow // []) | index("mcp__devtools-local")) != null and ((.permissions.deny // []) | index("mcp__devtools-local__drag")) != null and ((.permissions.deny // []) | index("mcp__devtools-local__upload_file")) != null and ((.permissions.deny // []) | index("mcp__devtools-local__take_heapsnapshot")) != null' .claude/settings.json` must print `true`.
   7. **Tell the user** to approve the project MCP server when Claude Code asks, then **restart**. A session started before `.mcp.json` existed runs only user-scope servers, so a smoke test from it proves nothing.
   8. **After the restart:** run `/devtools-test setup` (it fills the profile with the user, checks Chrome and Node, and smoke-tests the server: the tools are found, `https://example.com/` is refused, the app origin is allowed, `browser-tester` sees the tools, and the least-privilege probes show that `research-specialist` and `code-digester` cannot reach the server, that `browser-tester` sees no other browser server, and that `drag` is denied; a built-in agent with no `tools:` pin, such as `general-purpose`, can still reach it). If the project has no Playwright suite, run `/playwright-setup`.
7. **Fill the placeholders.**
   - `.claude/skills/local-workflow/SKILL.md` Skill map: replace the `<your domain A>` / `<your domain B>` rows with the project's real skills (often just the research row at first).
   - **Standing invariants, in one place.** Add the section below to the root `CLAUDE.md`, one line per invariant. The agents and the brief reference point to it and hold no copy, so this is the only list to fill.
     - No `CLAUDE.md` and no `AGENTS.md`: create `CLAUDE.md` with the section.
     - `AGENTS.md` and no `CLAUDE.md`: Claude Code reads `AGENTS.md` only while no `CLAUDE.md` exists. Either put the section in `AGENTS.md`, or create `CLAUDE.md` with `@AGENTS.md` as its first line and the section below it.
     - `CLAUDE.md` exists: show the user the section and add it when they approve. It is their file.
     - The Codex mirror is installed too (`DEPLOY-CODEX.md`): put the section in `AGENTS.md` only, and make `@AGENTS.md` the first line of `CLAUDE.md`, so both runtimes read one list.

     ```markdown
     ## Standing invariants

     Every change must hold these. Reviewers check each one on every delta.

     - **<Invariant name>.** <The rule and its owning file or helper, for example "all writes to <table> go through <helper> in <path>">.
     ```

     Typical candidates: the single choke point for a sensitive mutation, authorization boundaries, secret handling, input validation at the API edge, caching rules for per-user data, timezone and date rules, and what must never reach a log or a third party. Keep it to what must hold on EVERY change; domain detail belongs in skills. A project with no invariants yet leaves the section out, and the reviewers say so in their reports.
   - `<your typecheck>`, `<your lint>`, `<your unit tests>` in the skill: the project's real commands.
   - `grep -rn '<your ' .claude docs/agent-knowledge` and `grep -n '<Invariant' CLAUDE.md AGENTS.md` list what is left. If Step 6b ran, the browser-testing profile's slots are expected to remain until `/devtools-test setup` fills them.
8. **Models.** Agents ship with aliases (`model: opus`; `model: fable` for `deep-analyst`; `model: sonnet` for the optional `browser-tester`) and explicit `effort:`. To hold a tier regardless of the session's model, pin full model IDs and update `.claude/rules/agents-roster.md`, which explains the tradeoff.
9. **Restart** the session so the new agents, skills and hooks register, then smoke-test: dispatch `code-digester` on one small file and check its report ends with `CITATION_CHECK: pass`. Then run `python3 .claude/skills/local-workflow/scripts/check-glossary.py .`; it must end with `problems: 0`. If Step 6b ran, approve the `devtools-local` server when asked.
10. **Later, as subsystems emerge:** add a `<prj>-<domain>-expert` per major subsystem (see Path B step 3), then restart. The glossary starts with the workflow's own terms and grows at every kickoff; seed an area in one go when it has enough code to name (see Path B step 5b).
11. **Clean up.**

---

## Path B: existing project (baseline plus domain experts)

1. **Ask which domains to cover first** ("Which subsystems do you want dedicated expert agents for?", for example `billing`, `auth`). Map each to its code and, if one exists, its skill under `.claude/skills/<domain>/`.
2. **Do Path A steps 1–9.**
3. **Branch a domain expert per chosen domain.** Pick a short project prefix `<prj>` (for example `shop`, `api` or `app`) and reuse it. For each domain, either:
   - **Guided (recommended):** dispatch `localworkflow-sync`. It reads `.claude/skills/local-workflow/references/domain-expert-template.md` plus the domain's skill and code, and returns the new agent file, its `docs/agent-knowledge/domain/<domain>.md` note, and the Skill map, roster and `docs/agent-knowledge/INDEX.md` edits. Apply them (a `bulk-editor` pass works well).
   - **By hand:** copy the template to `.claude/agents/<prj>-<domain>-expert.md`, fill every `<…>` placeholder, and add its Skill map row, its row in `.claude/rules/agents-roster.md` and its domain note.
4. **Restart** so the experts register.
5. **Digest the codebase.** Invoke `/local-workflow` with an investigation task; it fans out `code-digester` and the new experts. Their knowledge-note proposals land in `docs/agent-knowledge/PROPOSALS.md`; validate each, then apply, reject or defer it (agents propose; the main thread applies).
5b. **Seed the glossary.** Invoke `/local-workflow` with: "Seed the project glossary. For each area of the project, list its own names, the engineering terms it relies on, the words its screens and messages use, and the pairs that are easy to confuse."
   - One reader per area (the area's expert, or `code-digester`) returns its terms with `path:line`. A few readers at a time is enough.
   - The main thread condenses each report into `docs/agent-knowledge/glossary/<area>.md`, adds the area's row and its Phrasebook lines to `docs/agent-knowledge/glossary.md`, and runs `python3 .claude/skills/local-workflow/scripts/check-glossary.py .` until it ends with `problems: 0`.
   - Then a different reader checks each area file against the code, claim by claim. The script only proves that the paths and names exist; a first draft still gets a few behaviours wrong.
   - Skim the Phrasebook yourself and change any phrase you would not say. From then on the glossary grows by itself at each kickoff.
6. **Verify.** `ls .claude/skills/local-workflow/references/playbooks .claude/agents .claude/rules docs/agent-knowledge` shows the nine playbooks, nine house agents plus each expert, five rules and the knowledge scaffold with `glossary.md`, `glossary/` and `PROPOSALS.md`. `grep -n '^## Standing invariants' CLAUDE.md` (or `AGENTS.md`) finds the invariants section, unless the project has none yet. With Step 6b done, it also shows `browser-tester.md`, `.claude/skills/devtools-test` and `.claude/skills/playwright-setup`. Then clean up.

---

## Optional: SessionStart reminder

A SessionStart hook can echo one line so every session opens with the contract in view (the inbox hook from Path A step 5b already adds its own line while proposals are pending), for example:

```
local-workflow: kick off first (plain summary, glossary in docs/agent-knowledge/glossary.md); main thread owns scope, decisions and the final answer; delegate bounded work to house agents (.claude/agents); code-reviewer after code changes; shared knowledge in docs/agent-knowledge (agents propose, a hook files each proposal in PROPOSALS.md, you dispose of every one)
```

---

## Cleanup (both paths)

```
rm -rf claude-local-workflow
```

Nothing installed depends on the kit folder.
