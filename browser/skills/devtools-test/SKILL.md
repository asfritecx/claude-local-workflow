---
name: devtools-test
description: Test the running local web app in a real Chrome through the project's pinned Chrome DevTools MCP server (devtools-local), covering what a Playwright suite does not check (console errors, CSP violations on every route, network origins and telemetry leaks, per-resource headers, client storage, emulated mobile, failed saves, the manifest, Lighthouse audits (accessibility, SEO, best practices) and performance traces, back-navigation after lock or sign-out). Use after a rendered-UI, header, cookie, CSP, manifest or client-storage change, to reproduce a UI bug, or when asked to "test in a real browser", "run a DevTools pass" or "/devtools-test". Use "setup" to fill the project's browser-testing profile and prove the MCP server works. It is local synthetic evidence that adds to the Playwright suite, never a replacement for it and never physical-device or screen-reader acceptance.
argument-hint: "[setup | run [check groups, for example A-E; default A-J]]"
user-invocable: true
allowed-tools:
  - mcp__devtools-local__list_pages
  - mcp__devtools-local__new_page
  - mcp__devtools-local__select_page
  - mcp__devtools-local__close_page
  - mcp__devtools-local__navigate_page
  - mcp__devtools-local__wait_for
  - mcp__devtools-local__take_snapshot
  - mcp__devtools-local__take_screenshot
  - mcp__devtools-local__click
  - mcp__devtools-local__hover
  - mcp__devtools-local__fill
  - mcp__devtools-local__fill_form
  - mcp__devtools-local__type_text
  - mcp__devtools-local__press_key
  - mcp__devtools-local__handle_dialog
  - mcp__devtools-local__evaluate_script
  - mcp__devtools-local__list_console_messages
  - mcp__devtools-local__get_console_message
  - mcp__devtools-local__list_network_requests
  - mcp__devtools-local__get_network_request
  - mcp__devtools-local__get_css_styles
  - mcp__devtools-local__emulate
  - mcp__devtools-local__resize_page
  - mcp__devtools-local__lighthouse_audit
  - mcp__devtools-local__performance_start_trace
  - mcp__devtools-local__performance_stop_trace
  - mcp__devtools-local__performance_analyze_insight
---

# DevTools test: a live-browser pass over a throwaway local stack

This skill drives the project's app in a Chrome launched by the project's pinned `devtools-local` MCP server (`.mcp.json`). The server runs with a temporary profile, no usage statistics, no CrUX lookups, and a URL allowlist of exact origins. The server is named `devtools-local`, not `chrome-devtools`, so a user-scope Chrome DevTools server cannot take its place: never use `mcp__chrome-devtools__*` tools for this skill. Tool, flag and privacy facts are in `docs/agent-knowledge/research/chrome-devtools-mcp.md`.

Everything project-specific lives in one file, the **profile**: `docs/agent-knowledge/engineering/browser-testing-profile.md`. This skill and its references never change per project. The checks are in `references/checks.md` (groups A to K), the recorded tool and session lessons in `references/session-quirks.md`, and the launcher the main thread needs in `references/launcher-contract.md`.

## Modes

- **`setup`:** get a project ready for browser passes. See "Setup mode".
- **`run [groups]`:** run a pass. The default is all of A to J, plus K and the profile's project groups when the brief asks. See "Run mode". `run` is BLOCKED until the profile has no unfilled slot.

## What it is not

- It does not replace the Playwright suite (profile section 13). Run the suite as well when a change touches its surface, and use the `playwright-setup` skill if the project has none.
- It is host Chrome only: no Firefox or WebKit evidence, and no physical-device, installed-PWA or Home Screen acceptance.
- It is not screen-reader evidence. DevTools shows what the browser exposes to assistive technology, not what a screen reader says. Every report lists live speech under NOT COVERED.
- It does not exercise anything the profile lists in section 12 (for example HTTPS-only behavior over plain HTTP, or a production bundle that differs from the served build). Every report copies that list into NOT COVERED.
- It never touches real data. The stack serves an isolated copy against a disposable store (profile section 4); the owner's `.env`, data directories, real database and real ports are out of bounds.

## Roles

- **Main thread:** owns the launcher lifecycle (`up`, `status`, `down`), the session handoff, any per-run secret, the two-phase dispatch and the final report.
- **`browser-tester`:** a house agent that preloads this skill. It runs the brief's check groups in the browser and returns the report below. It runs `status` only; never `up`, `down` or a handoff command.
- If `browser-tester` returns BLOCKED because it cannot see the `mcp__devtools-local__*` tools, run the catalog on the main thread yourself, and say so in the report.

## Setup mode

Use this in a fresh project, or after the stack's origins change. Do the steps in order and stop at the first failure.

1. **Detect the project.** Read the package manifest, the framework config, the dev and start scripts, the auth setup and any existing launcher (`scripts/`, `tools/`, a Makefile). Note whether the project already has a Playwright suite.
2. **Open the profile** `docs/agent-knowledge/engineering/browser-testing-profile.md`. The browser-layer install creates it; if it is missing the browser layer is not installed, so stop and tell the owner to install it. Fill every slot with the owner, one section at a time, from the project's own source. Do not invent values. For a slot that does not apply, write `none` and the reason. A slot that depends on something not built yet (the launcher command, token format and build time, the environment variable names in sections 2 to 4) stays unfilled until it exists, so `run` stays BLOCKED; never write `none` for it. List what is still open at the end.
3. **Check the prerequisites.** `google-chrome --version` on Linux, or `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --version` on macOS, must report Chrome 149 or newer, because the allowlist flags need it. `node --version` must satisfy `^20.19 || ^22.12 || >=23`. `npm view chrome-devtools-mcp version` shows the newest release; the pin in `.mcp.json` is deliberate, so change it only after reading the research note's flag table.
4. **Write the allowlist.** Put the profile's section 1 patterns into the `--allowed-url-pattern` entries of `.mcp.json` (exact ports, never a wildcard port; `about\\:blank` escaped in JSON). Use an app port that is not the framework's default dev port (3000, 5173, 8000, 8080 and the like): the owner's own dev server will want that port, and an allowlist that admits it would let the browser reach the real stack. Make sure `.claude/settings.json` allows `mcp__devtools-local` and denies the three unused tools (`upload_file`, `drag`, `take_heapsnapshot`).
5. **Launcher.** If the project has none, read `references/launcher-contract.md` and plan one with the owner: it is a small program in the project's own language, and the contract says what it must guarantee. Do not start the stack for the owner without their go-ahead. If the app is already running at the profile's origin on a disposable store, the owner may run the pass against that instead, after confirming that its store is the disposable one named in profile section 4 (never a real store); record which in the report.
6. **Approve and restart.** A project MCP server needs the owner's approval when Claude Code asks, and a session started before `.mcp.json` existed runs only user-scope servers. Tell the owner to approve and restart; a smoke test from the old session proves nothing.
7. **Smoke test** (after the restart):
   1. ToolSearch `select:mcp__devtools-local__list_pages` finds the tool.
   2. `new_page` to `https://example.com/` is refused with "blocked by blocklist/allowlist rules". If it navigates, the wrong server is answering: stop.
   3. `new_page` to the profile's app origin is allowed (when the stack is up).
   4. A `browser-tester` dispatch sees the tools through ToolSearch. If it does not, the main thread runs the catalog.
   5. **Least-privilege probes** (the denials are inferred from the docs until this step has run, so run it): the same dispatch searches ToolSearch for `mcp__claude-in-chrome__` and `mcp__chrome-devtools__` tools and must find none; a `research-specialist` dispatch (the only house agent with no `tools:` pin, so the only one that depends on the `disallowedTools` edit) asked to call `mcp__devtools-local__list_pages` must fail, and so must a `code-digester` dispatch; a call to `mcp__devtools-local__drag` from the main thread must be denied; and a `browser-tester` dispatch asked to ToolSearch `select:mcp__devtools-local__drag,mcp__devtools-local__upload_file,mcp__devtools-local__take_heapsnapshot` must load none of them (this is what shows the `deny` entries bind a subagent). A probe that succeeds is a setup failure: report which entry did not bind (the `deny` rule, the agent's `disallowedTools`, or the `tools:` pin) and do not run a pass until it is fixed.
8. **Report** what was filled, what is open, and the smoke-test result with evidence labels.

## Run mode

### Preconditions (main thread)

1. **The profile is complete.** `grep -n '<yo[u]r ' docs/agent-knowledge/engineering/browser-testing-profile.md` prints nothing. If it prints anything, stop BLOCKED and run setup.
2. **The tools exist.** ToolSearch finds `mcp__devtools-local__list_pages`. If it does not, the server is not connected: check `/mcp`; a new project server needs the owner's approval and a restart. Stop with BLOCKED rather than switching to another browser tool.
3. **The disposable store is reachable and named exactly as profile section 4 says.** The launcher gets its connection details only through the environment variables the profile names, and they reach it without entering a transcript. Two ways are allowed: already exported in the environment the shell call inherits, or sourced inside the same shell call from an env file the owner provides, without echoing it. Never type a value inline, and never put one in a brief, report or file. If neither way works, or the permission layer refuses the command, stop BLOCKED and ask the owner to run it with `! <command>`. A refusal is final; do not re-route it.
4. **The ports are free and the machine is quiet.** The launcher refuses a busy port and never stops a process it did not start. No Playwright run, live-database suite or other build is running.
5. **Proof of the pinned server, every run, before any session.** The `devtools-local` name keeps a user-scope `chrome-devtools` server (unpinned, no allowlist) from answering, but the name proves nothing about the flags the running process was started with. So the first browser action of every run is catalog check A.1: `new_page` to `https://example.com/` must return the allowlist error, and then `new_page` to the profile's reserved origin must be blocked too (make the second attempt only when the first was blocked, so an unpinned browser never reaches the owner's real stack). If either one navigates, a same-named server with a persistent profile and no allowlist is answering: stop BLOCKED at once and close that page. Never mint a session, never send credentials, never give a secret to that browser. The main thread mints nothing until it holds this run's passing A.1 result (from the agent's first report, or from its own calls when it runs the catalog itself). Exactly the allowlist error counts as blocked: a connection error from the reserved origin only means that stack is down.

### Bring-up (main thread)

The launcher contract is one stdout line per call (profile section 2; full rules in `references/launcher-contract.md`):

```
<launcher> status
  ready: <origin> run=<token>             exit 0
  partial: <detail> run=<token|unknown>   exit 1
  stopped: no devtools run exists         exit 1
```

1. Run `status`. If a run exists, it is not this task's: never tear it down and never hand a session to it. Stop and ask the user.
2. Run `up` with the profile's environment. It refuses if a run exists, if a port is busy, or if the store name is wrong. It builds and serves an isolated copy, resets the disposable store, and prints only the `ready:` line. The build takes minutes, so run the call in the background or give it an explicit timeout of up to 600000 ms.
3. Run `status`. Go on only if it prints `ready:` with the profile's origin and a `run=` token. That token is the ownership token for the brief and for `down`. Use the profile's hostname exactly.
4. If the project's sign-in or unlock step takes a per-run secret (a passphrase, a password), generate one now. It is synthetic and dies with the run. It goes only into the second message to the agent, never into the first brief, a file, a note, a spec or a commit, and a secret a person chose is never reused.

### Session handoff (two phases; the only flow)

The session is handed over only after the browser has proved itself.

1. **Dispatch 1 (no session, no secret).** The brief carries the origin and the run token, and no handoff URL, credentials or secret. The agent runs the server proof (A.1) and every signed-out check (A.2 to A.4, and the signed-out rows of group D when D is in scope), then returns its report so far ending with the line `ready for handoff`. A BLOCKED server proof ends the run here. With the "none" session strategy there is no second phase: the agent continues with the rest of the groups.
2. **Mint (main thread).** Only after a passing A.1:
   - *Seeded handoff:* run the profile's handoff command with the working directory it names. Run it in the background: it blocks until the URL is used or expires. Read its first stdout line, which carries the one-shot URL.
   - *UI login:* no minting. The second message carries the synthetic credentials.
3. **Continue the same agent.** Send the URL (or the credentials) and any per-run secret to the SAME agent with `SendMessage`, straight after minting. Never start a new agent for the signed-in phase except through the full two-phase flow. The A.1 proof belongs to the server process, not to the agent: the session has one MCP server and one browser, so step 4 repeats the external-origin attempt in the same turn, right before the URL or the credentials are used, and two testers must never run at once (they would share one cookie jar).
4. **Agent.** It first repeats the A.1 external-origin attempt (`new_page` to `https://example.com/`) and stops BLOCKED, without using the URL or the credentials, if that navigates. Then its first action is `navigate_page` to the URL, exactly once (or the single sign-in through the real form). It follows the app's own post-sign-in states (profile section 3). It runs no signed-out check after it has the URL or credentials.
5. **If the handoff fails** (the URL expired or was used, the page lands on the sign-in route, or the navigation errors), the agent stops and reports, without the URL. Mint a new one and send it to the same agent the same way. Mind the profile's limiters (section 9): a repeated setup or unlock counts against them.

Never print the handoff URL or its token in a report, a note or a later message, used or not. Never print a cookie value, a password or a passphrase.

### Session mechanics (both roles)

- **Page:** call `list_pages`, then `new_page` with the origin (or `select_page` on an existing one), and keep its `pageId`. Every page tool needs it.
- **URLs:** navigate only to paths under the profile's app origin, plus the handoff URL once. The allowlist blocks every other origin and port. The two off-origin attempts of check A.1 are the only exception, and they must fail.
- **Routing:** the server sends each request to the route for the session's state (profile section 5). An unexpected redirect is usually a state change, not a bug; check the state before reporting it.
- **Ready marker:** wait for the profile's ready marker (`wait_for` a heading or control) before `take_snapshot`. A snapshot taken too early describes a loading shell.
- **Acting:** `take_snapshot` first and act on its `uid`s. After each action, `wait_for` the expected text or snapshot again; never act on a stale snapshot. Prefer snapshots to screenshots. Find controls by role and accessible name, as the project's Playwright specs do, and read the spec or helper you need with a bounded read.
- **Budget.** Respect the limiters in profile section 9. Leave the window between the attempts that share one. On a "too many attempts" message, stop BLOCKED; never retry through it.
- **Collect before you move on.** Console and network lists reset at each navigation. Read them before navigating away, or pass `includePreservedMessages` / `includePreservedRequests` (the last three navigations).
- **Files:** screenshots, traces, Lighthouse reports and snapshot files go inline or to the OS temp directory (`$TMPDIR`, or `node -p "require('os').tmpdir()"` when it is unset; on macOS under `/var/folders/`), which is the server's default file root. On macOS the server refuses `/tmp` and the Claude scratchpad (on Linux the root is normally `/tmp` itself), and a relative `take_snapshot` path once wrote into the repository root. Never write artifacts into the repository. They can hold synthetic but private-looking values, so name the files in the report and never paste their content into a knowledge proposal.
- **Network emulation:** `emulate` refuses every `networkConditions` value, `Offline` included, while a URL allowlist is set. The catalog's G.4 and H use a page-level `window.fetch` wrapper instead. The wrapper has side effects the catalog declares; restore `window.fetch` and reload before any other check.
- **`get_network_request` is for signed-out requests only.** It prints the request's `cookie:` header with its value, and every request made after the session starts carries the session cookie. So never call it on the handoff request, and never on any request made after the handoff, whatever the reason. After the handoff, read response headers and bodies with `evaluate_script` and `fetch`, and read requests only through `list_network_requests` (method, URL, status, type). A check that would need a request body or a `Set-Cookie` header on an authenticated request is not run; it goes under NOT COVERED.
- **Secrets in evidence:** never report a cookie value, the handoff URL, a password or a passphrase. Never press a "show password" control before a snapshot or screenshot.
- **Known quirks:** read `references/session-quirks.md` before the first pass; it saves wasted steps.

### Dispatch (main thread)

Send `browser-tester` a brief that follows the brief contract (`.claude/skills/local-workflow/references/brief-contract.md`).

- **CONTEXT** carries the origin, the run token and the `ready:` line the main thread's own `status` call just printed (paste it again into every continuation message). It carries no handoff URL, no credentials and no secret; those arrive later by `SendMessage`. The agent checks that `status` shows both and returns BLOCKED on a mismatch.
- **SCOPE** names the groups from `references/checks.md` and the profile's project groups: all of A to J by default. K runs only when you want the lock, sign-out and cross-tab checks; it ends signed out, so it runs last and nothing can follow it without a new handoff.
- **FORBIDDEN** says: no `up`, `down` or handoff command; no `drag`, `upload_file` or `take_heapsnapshot`; no origin outside the brief (apart from the two A.1 attempts, which must fail); no `get_network_request` on the handoff request or on any request made after it; no repository writes; the profile's never-activate list (section 10).

Run one `browser-tester` at a time: the launcher serves one run and one disposable store, and a second agent would race the first on its session and its limiters.

**Budget.** A full pass is long, and one dispatch will not hold it. Split it by group set and continue the same agent with `SendMessage` between sets:

1. the server proof and the signed-out checks (A.1 to A.4, signed-out D rows), ending `ready for handoff`;
2. the handoff and the baseline after it (the rest of A), then B, C, D and E;
3. F, then any project groups;
4. G and H;
5. I and J;
6. K, last, because it locks and signs out.

Every continuation message whose set includes an unlock or a sign-in carries the secret again: an agent whose own context was compacted no longer holds it, and it must not look for it anywhere else (an attempt to recover it from the transcript was refused, correctly, and the agent stopped).

If the agent's context runs out between sets, start a new agent only through the full two-phase flow: it runs A.1 again, and you mint a new handoff for it.

### Teardown (main thread)

Run `down` only when `status` still shows `run=` equal to the token of the run this task started, then `status` to confirm it prints `stopped: no devtools run exists`. A `partial:` line shows the token once the launcher has claimed the run, and `run=unknown` before that: run `down` for such a run only when this task started that `up` and no other session could have, otherwise ask the user. A `partial: untrusted state` line is never yours to remove; `down` refuses it, and you never open the files in that directory yourself to find out why: a state file holds the run's signing secret, and reading it would put the secret in the transcript. Tell the owner which directory to inspect. Close the pages you opened. Afterwards nothing should listen on the app port, and the isolated copy should be gone. A handoff that was minted and never used keeps its port busy until it expires; stop that background process or wait for its expiry line before checking the port.

### Report

- One row per group: **PASS**, **ISSUES** or **BLOCKED**, each with its evidence. A check that could not run is BLOCKED, never PASS.
- Evidence labels (`ran`, `read`, `inferred`, `unknown`) as in the brief contract. The verification level is `live-ui-verified (local synthetic, host Chrome, <scheme from the profile>)`.
- **Findings:** severity, the route and steps to reproduce, the tool output quoted verbatim, and the source file that sets the expectation.
- **NOT COVERED** always carries the profile's section 12 and every check that would have needed `get_network_request` on an authenticated request.
- **Declared residuals:** a check the profile or catalog marks "declared residual" is reported BLOCKED with its reason; the main thread records it as a residual with the owner's required elements.
- **Regression candidates:** each finding a Playwright spec could pin down, with the spec file it belongs in and the assertion it would make. This feeds rule capture (`.claude/skills/local-workflow/references/rule-capture.md`). Propose; do not write the spec unless the user asks.
- **Lessons:** a durable tool or stack quirk you hit goes into a proposal for `references/session-quirks.md` or the research note, and for a project fact into the profile.
- Never change app code on a finding without the user's approval.
