# Provenance of the browser layer

Kit-only record. This is the one file under `browser/` allowed to name the downstream projects; `tools/validate-kit.sh` enforces that. Nothing here is installed.

## Stamp

Written 2026-10-04 against:

- **myfinance**, working tree on 2026-10-04. The port of the `devtools-test` method into that project was built but **not committed**, so there is no commit to cite. Treat the stamp as a date, not a revision.
- **lacommsa**, commit `8a98fa3` (branch `codex/phase4-organization`, with uncommitted review-fix work in the tree that this layer did not use).

The kit has no CI, tags or changelog; the only version marker for the rest of the kit is the sync line in the top-level `README.md`.

## Where each part came from

| Kit part | Source | What changed in the lift |
|---|---|---|
| `skills/devtools-test/SKILL.md`, `references/checks.md`, `references/session-quirks.md` | myfinance `devtools-test` skill, catalog and run notes; lacommsa's earlier, smaller version | Every project fact moved into the profile; project groups dropped; the two-phase handoff, the per-run server proof and the report model kept; 35 recorded lessons grouped by category |
| `skills/devtools-test/references/launcher-contract.md` | myfinance launcher scripts and its design decision log; lacommsa's Python launcher (`status` contract) | Documentation only: the contract, the guards, the handoff mechanics and an adaptation recipe. No code is shipped |
| `agents/browser-tester.md`, `codex/agents/browser-tester.toml` | both projects' `browser-tester` agents | Server key renamed to `devtools-local`; tools pinned to the reader allowlist plus exactly `mcp__devtools-local`; project limiter, canary and share-target lines moved to the profile |
| `mcp/*`, `codex/mcp/config-snippet.toml` | both projects' `.mcp.json` and settings; the Codex install record in lacommsa | One pin, exact-port allowlist, escaped `about\\:blank`; Codex entry written from the Codex MCP table format, not copied |
| `knowledge/research/chrome-devtools-mcp.md` | myfinance research note | The adoption section dropped; two stale lines corrected (the exact-port allowlist pattern is confirmed live; `upgrade-insecure-requests` on http and `--redactNetworkHeaders` stay open) |
| `knowledge/research/playwright-behaviors.md` | lacommsa research note on focus, disabled state and scrollbars | Original fetch date kept so a re-check is due on its own TTL; the component-library section dropped |
| `knowledge/engineering/ui-and-browser-testing.md` | myfinance engineering notes | Generic lessons only, plus an append section for project findings |
| `skills/playwright-setup/*` | myfinance and lacommsa Playwright configs, auth setup and CI; both projects' harness notes | Rewritten as decisions plus templates with a token table; checked against current Playwright docs |

## Versions verified on 2026-10-04

| Package | Version | How |
|---|---|---|
| `chrome-devtools-mcp` | 1.10.1 (pinned in the MCP snippets) | `npm view chrome-devtools-mcp version` |
| `@playwright/test` | 1.63.0 (an example in the skill, not a pin) | `npm view @playwright/test version` |
| `@axe-core/playwright` | 4.13.0 (an example, not a pin) | `npm view @axe-core/playwright version` |

Chrome 149 or newer and Node `^20.19 || ^22.12 || >=23` are the prerequisites the MCP release documents.

## Decisions taken with the owner

- The layer is optional and asked in the installers' Step 0 (the git guard is the precedent), so API-only projects stay untouched.
- The launcher is documented, not shipped.
- The kit gets its own hermetic validation (`tools/validate-kit.sh`) plus an owner-assisted install smoke test.
- Claude runtime first, with a thin Codex twin.

Decisions taken without a question, by design:

- MCP server key `devtools-local` rather than `chrome-devtools`: myfinance observed a same-named user-scope, unrestricted server answer for `https://example.com` instead of the pinned one.
- `browser-tester` on `sonnet` / `high`, colour `green`; Codex `gpt-6-luna` / `max` / `read-only`. Codex tiers stay per runtime.
- The Playwright config template fixes `workers: 1`: one disposable store backs the suite, and `reuseExistingServer: false`, because Playwright's `webServer` with `true` accepts whatever answers on the URL without identifying it, and a developer's own server may be connected to a real store.

Decisions taken after the adversarial and skill-audit reviews of this layer (2026-10-04):

- **Least privilege is enforced, not described.** A server-level `tools:` pin plus a project-wide `allow` grants every tool of the server, and a skill's `allowed-tools` only pre-approves. So `settings-snippet.json` denies the three tools a pass has no use for (`upload_file`, `drag`, `take_heapsnapshot`), `browser-tester` carries `disallowedTools: mcp__claude-in-chrome, mcp__chrome-devtools`, and install edits E19 to E21 add `mcp__devtools-local` to `research-specialist`'s `disallowedTools` (an agent with no `tools:` pin inherits every tool, this server's included).
- **`get_network_request` stays prose-banned, not denied**, because group A.2 to A.4 and the signed-out rows of D use it before any session exists. The risk (a compacted agent calls it after sign-in and puts the session cookie in the transcript) is accepted and documented in four places.
- **`browser-tester` keeps `Bash`** (it runs the profile's `status` command). Only prose limits it from running `up`, `down` or `handoff` or reading the state directory; the Codex twin's read-only sandbox enforces more. Dropping `Bash` and having the main thread paste a fresh `ready:` line into every message was considered and left as a future option; the pasted-line check is already required.
- **Wildcard allowlist ports are forbidden** (the launcher pins a fixed https port), the placeholder app port is 4310, not a framework default, and the launcher contract requires a positive marker that only the disposable store holds, an allowlist of one for the database name and port, and a re-serialized URL for the children.
- **Built-in agents** such as `claude` and `general-purpose` inherit every tool, including this server's; the kit does not (and cannot) pin them. Treat the server as reachable by any agent a project dispatches that has no `tools:` pin.

## Known gaps and unverified items

- **Codex project-scoped MCP config** is inferred, not confirmed. `codex mcp list` is the check. Codex has no equivalent of the Claude `deny` entries, so the unused-tool ban is prose there.
- **Subagent access to MCP tools through `ToolSearch`** is supported by one downstream observation and not asserted by the documentation. The fallback (the main thread runs the catalog) is documented in `devtools-test`.
- **Whether a server-level name in `disallowedTools` or `permissions.deny` binds subagents and tools loaded through `ToolSearch`** is inferred from the documentation. Setup step 7.5 (the least-privilege probes) is what verifies it, and it has not been run from the kit.
- **Whether the URL allowlist bounds page-script requests** (`fetch`, `sendBeacon`, WebSocket, redirects) or only navigations is unverified; check A.2 carries an advisory probe. Whether `upload_file` is bounded by `--filesystemRoot` is also unverified (it is denied anyway).
- **Same-named MCP server precedence** across local, project and user scope in Claude Code is unverified; the distinct name `devtools-local` and the per-run proof A.1 are the mitigation.
- **Launcher gaps** in the reference implementations that the contract does not claim to cover: the file-trust checks on reading a run's state, and the handoff's network I/O, have no tests.
- **`ci.yml.tmpl` hard-codes `cache: 'npm'`** while the install command is a token. A project on another package manager edits that line.
- **Not exercised:** the seeded-session handoff is reference material and was never run from the kit. The install smoke test is owner-assisted and is recorded by the person who runs it, not here.
- Two stale counts in `skills/local-workflow/references/adding-a-subagent.md` and `domain-expert-template.md` still say "eight" house tiers where the README says nine. They predate this layer and are unchanged.
- `rules/agents-roster.md` still says "The kit ships aliases (`opus`, `fable`)" after install edit E01 adds a `sonnet` row. Left unedited: a new edit would shift the Claude, Codex and knowledge edit ranges that both installers name.
- **Validator limits.** `tools/validate-kit.py` checks path case on the case-sensitive segments below the kit root (macOS would otherwise accept `Checks.md` for `checks.md`), runs the DEPLOY.md jq commands only against a copy of `browser/mcp/`, and under `--e2e` counts a run as green only when it prints `3 passed`. It has not been run on Linux. `--e2e` binds a free port and then releases it, so another process could take the port before the run; it serves on `127.0.0.1` while the base URL says `localhost`, which a Node without IPv4 fallback might not reach.

## Downstream follow-ups (not part of this change)

- lacommsa's `lw-update` diffs only `skills/`, `agents/`, `rules/` and `hooks/` and asks before `codex/`, so a new `browser/` directory is invisible to it. Extend its diff list to include `browser/`.
- lacommsa names its server `chrome-devtools`, with the same name-clash risk. Rename it to `devtools-local` when it adopts this layer.
- Feed the corrected research-note lines back to myfinance.
- Record the two untested launcher gaps above in each project's own launcher notes.
