# Browser testing profile

This is the one file that holds every project fact the `devtools-test` skill, the `browser-tester` agent and the `playwright-setup` skill need. The skills and the check catalog stay generic and are never edited per project; this file is. Fill it with the owner (`/devtools-test setup` walks through it), keep it current, and treat every value as advisory until re-verified against code (see `docs/agent-knowledge/INDEX.md`).

`devtools-test run` stops with BLOCKED while any `<your` token is left in this file. Replace each token with a real value, or with the word `none` plus the reason when the slot does not apply. Never write a secret, a password, a cookie value, a real email or a connection string here; name the environment variable instead.

Last verified: `<your date and commit>`

## 1. Stack and origins

- **App origin** (exact scheme, host and port): `<your app origin, for example http://localhost:4310>`. Use a port other than the framework's default dev port (3000, 5173, 8000, 8080 and the like): the owner's own dev server will want that one, and an allowlist that admits it lets the browser reach the real stack. Never a wildcard port.
- **Scheme:** `<your scheme: http or https>`. Over `http`, HTTPS-only behavior (HSTS, the `Secure` cookie attribute, cookie prefixes, `upgrade-insecure-requests`) cannot be observed and goes under NOT COVERED (section 12).
- **Hostname rule:** `<your hostname rule, for example "use localhost exactly, never 127.0.0.1, because the auth origin and the URL allowlist name localhost">`
- **Handoff origin** (seeded-session handoff only): `<your handoff origin, or none>`
- **URL allowlist patterns.** These must equal the `--allowed-url-pattern` entries in `.mcp.json` (Claude Code) and in the Codex `[mcp_servers.devtools-local]` entry when the project uses Codex, one per line, exact ports. `about\:blank` is always present, with the colon escaped:
  - `<your pattern for the app origin, for example http://localhost:4310/*>`
  - `<your pattern for the handoff origin, or remove this line>`
  - `about\:blank`
- **Off-origin canary targets for check A.1:** `https://example.com/` and `<your reserved origin, the owner's real stack that must stay out of reach, for example http://localhost:3001/; with no real stack to protect, any unused loopback port outside the allowlist, such as http://localhost:3999/>`. Both must be blocked.
- **Ports the pass must never touch:** `<your reserved ports, for example the owner's real stack and database>`

## 2. Launcher (the main thread's job; the contract is `references/launcher-contract.md` of the `devtools-test` skill)

- **Command prefix:** `<your launcher command, for example npx tsx scripts/devtools/stack.ts>`
- **`status`** prints exactly one line: `ready: <origin> run=<token>` (exit 0), `partial: <detail> run=<token or unknown>` (exit 1) or `stopped: no devtools run exists` (exit 1).
- **Ownership token** (the `run=` or `owner=` value that proves the run is this task's): `<your token format, for example devtools-<8hex>@example.test>`
- **`up`** builds and serves an isolated copy of the project. Typical duration: `<your build time>`. Run it in the background or with an explicit 600000 ms timeout. Exit 0 ready, 1 failed after cleanup, 2 refused with nothing created.
- **`down`** only for a run this task started (the `status` token matches).
- **Environment the launcher needs (names only):** `<your env var names, for example E2E_DATABASE_URL and E2E_ALLOW_RESET>`. The values reach the launcher through the inherited environment or an owner-provided env file sourced inside the same shell call. They never enter a brief, a report or a transcript.
- **Only the main thread** runs `up`, `down` and any handoff command. `browser-tester` runs `status`.

## 3. Session strategy

Pick one, delete the other two, and fill its details.

- **Seeded handoff.** A one-shot local URL sets the session cookie and redirects into the app. `<your handoff command, its working directory and its output lines>`. Used when sign-in is OAuth-only or otherwise cannot be typed.
- **UI login with synthetic credentials.** The brief carries a per-run synthetic account, sent only after check A.1 has passed. `<your sign-in route, field labels, the account format, who creates the account in the disposable store (the launcher's reset or a seed script) and the sign-in limit>`.
- **None.** The app has no authenticated area. Skip the handoff and run everything in one phase.

State after sign-in that the agent must handle (a second unlock step, a setup wizard, a consent screen): `<your post-sign-in states, or none>`.

## 4. Disposable data latches

- **Disposable database or store env var** (never fall back to the real one). Confirm with the owner that this store is disposable and holds no real data before the first `up`; a project with no store at all writes `none: no store` here and skips the rest of this section: `<your env var name>`
- **Second latch for destructive reset:** `<your env var name and required value>`
- **The one allowed database name:** `<your database name>`
- **The one allowed port** (an allowlist of one, like the name, not a list of ports to refuse): `<your database port>`
- **Positive marker** that only the disposable store holds, checked before the first `TRUNCATE` (for example a `devtools_disposable` table holding a fixed value, plus `current_database()` and the server's own port), or `none: no store`: `<your marker>`
- **Other stateful dependencies** (cache, queue, object store, mail relay, search index) and whether each is disposable behind its own check or disabled; an unset variable falls back to the client's default, often the owner's real local service: `<your dependencies and choices, or none>`
- **What the launcher resets, and the table or store list it keeps in sync with the schema:** `<your reset scope>`
- **Rows a migration seeds that the reset must put back:** `<your seeded rows, or none>`

## 5. Routes and the ready marker

- **Ready marker** (what to wait for before `take_snapshot`, so the snapshot does not describe a loading shell): `<your ready marker, for example a heading, a data attribute or a hydration flag>`
- **Routing by session state** (what a request lands on in each state, so an unexpected redirect is read as a state change first): `<your state to route map>`

| Route | Session state | Ready marker or notes |
|---|---|---|
| `<your public route>` | signed out | `<your notes>` |
| `<your protected route>` | signed in | `<your notes>` |

- **Routes that must 404 or redirect:** `<your list, or none>`
- **Overlays to open on every route** (dialog, sheet, popover, menu, notification center): `<your overlay list>`

## 6. Expected headers

Compare with the project's own source (the proxy or middleware, the framework config, the CDN config), and cite it in the `Protects:` line of each finding.

| Resource class | Expected headers | Source |
|---|---|---|
| Every path | `<your global security headers>` | `<your config file path>` |
| App route HTML | `<your CSP directives and report endpoints>` | `<your proxy or middleware path>` |
| Static assets | `<your static-asset header rules>` | `<your path>` |
| API health route | `<your health route, status and body>` | `<your path>` |
| Cache rules for authenticated responses | `<your cache-control expectation>` | `<your path>` |
| Report endpoints (CSP, client errors) | `<your endpoints and probe result, or none>` | `<your path>` |

## 7. Client storage allowlist

- **localStorage keys allowed:** `<your keys with what each holds, or none>`
- **sessionStorage, IndexedDB, Cache Storage, service workers:** `<your expectation, usually all empty or none registered>`
- **Cookie names:** `<your cookie names>`; the session cookie must not be visible to `document.cookie` (HttpOnly). Its attributes are not read (section 12).
- **Never in storage or the URL:** keys, tokens, passphrases, canary markers, decrypted values. `<your project-specific secret shapes, for the regexes in catalog group E>`

## 8. Canary

- **Format:** `CANARY-` followed by 8 random hex characters. `<your override, or keep the default>`
- **Flow that writes it** (the control and field where the canary is typed, with synthetic amounts or values only): `<your canary flow>`
- **Where it is expected:** the rendered page only. Never in a request URL, a console message, `document.title`, `location.href` or browser storage.

## 9. Rate limits and pass budget

List every limiter that bounds how many setups, sign-ins, unlocks or writes one pass may make, with the window, the count and whether successes count. Group E-to-K timing and the dispatch split follow from this list.

- `<your limiters, for example "sign-in: 5 per 60 s per user, successes included", or none>`

## 10. Never-activate controls

Controls a pass may open but never confirm or submit (destructive, irreversible, or outbound): `<your list, for example delete account, restore from file, export data, rotate or revoke an API key, send an email>`.

## 11. Project check groups and keyboard flows

- **Keyboard flows for group F** (each one a user path to drive with Tab, Enter, Space and Escape, with the spec or source that owns it): `<your flows>`
- **Project groups L, M, ... beyond the generic A to K** (name, method, expectation, source; or none): `<your project groups>`
- **Declared residuals** (checks that have no method on this stack, each with its reason): `<your residuals, or none>`

## 12. NOT COVERED (listed in every report)

- Live screen-reader speech.
- `<your https-only behavior over http, or none>`
- `<your production bundle or container differences from the served build, or none>`
- `<your authentication steps skipped by the session strategy, for example the OAuth round trip>`
- The session cookie's attributes (`get_network_request` would print its value, so it is never called after sign-in).
- `<your other limits of this stack>`

## 13. Playwright

- **Command to run the suite** (`none` and the reason if the project has no suite yet; `/playwright-setup` fills this section when it runs): `<your command, for example npm run test:e2e>`
- **Config, auth setup and support files:** `<your paths>`
- **Disposable-database latches the config enforces:** `<your env var names, matching section 4>`
- **Browsers and where they run:** `<your projects, and the container image on macOS if used>`

## 14. Rules and sources the findings protect

Rules, ADRs and docs a finding may cite in its `Protects:` line: `<your rule, ADR and invariant paths>`

## 15. Keep in sync

Re-check this file and the profile-dependent parts of `.claude/skills/devtools-test/references/checks.md` when any of these change: the server arguments in `.mcp.json` (and the Codex `[mcp_servers.devtools-local]` entry), the launcher contract, the proxy or middleware (CSP, matcher, cache headers), the routing rules, the storage keys, the limiters, the route tree, or a spec or helper named above. `<your project-specific files>`
