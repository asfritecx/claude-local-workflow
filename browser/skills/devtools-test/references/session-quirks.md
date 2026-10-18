# Session quirks and recorded lessons

Everything here was observed running real passes against a pinned `chrome-devtools-mcp` and a local synthetic stack, and then verified or corrected in review. Read it before the first dispatch. Items marked **(re-check)** are tied to a tool version or a browser version; when either changes, re-run the item before relying on it. The version facts are in `docs/agent-knowledge/research/chrome-devtools-mcp.md`.

## Server and allowlist

1. **A same-named server can answer instead of yours.** A user-scope server called `chrome-devtools`, with a persistent profile and no allowlist, answered a navigation to `example.com` while the project's pinned server was meant to. That is why the project server is called `devtools-local` and why check A.1 runs first, every time, before any session exists. If a run names tools `mcp__chrome-devtools__*`, it is the wrong server.
2. **Exact-port patterns work.** `--allowed-url-pattern=http://localhost:3000/*` was confirmed live (Chrome 154). A wildcard port, `https://localhost:*/*`, also works but admits every local https port, so the A.1 reserved-origin probe cannot pass beside a real https stack: use a fixed https port and an exact pattern.
3. **Escape the colon in `about\:blank`,** and write it `about\\:blank` inside JSON. Without the escape the pattern is rejected and the server will not start.
4. **A blocked `new_page` can still leave an `about:blank` tab.** Close it, or `list_pages` shows a stray page and later `select_page` calls pick the wrong one.
5. **Chrome 149 or newer** is required by the pinned server. Run the Chrome binary with `--version` during `setup` (on macOS `"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --version`), before the owner restarts anything.
6. **A Codex MCP connection can be stale** against the saved config: the live connection was made at session start. A gate that needs the server is BLOCKED until the connection is re-made; a restart of the session is the reliable fix. **(re-check)**

## Permission layer

7. **A classifier denial of harness setup is final.** If the permission layer refuses a launcher command, do not re-route it through another shell, an indirect `bash -c`, or a different tool. Supply the store variable through the inherited environment, or by sourcing an owner-provided env file **inside the same Bash call**, and otherwise stop and ask. Secrets never go into a brief, a transcript or a report.
8. **A compacted agent loses what it was told.** A passphrase or credential given once is gone after the agent's context is compacted. Every continuation message through `SendMessage` re-supplies the secret it needs, and says so.
9. **Writes outside the OS temp root are refused** by the server's path checks (see tool quirk 14). The agent's own Bash can write elsewhere, but it must not: the browser-tester is read-only toward the repository.

## Tools

10. **`emulate` refuses every `networkConditions` value, `Offline` included, while a URL allowlist is set.** Real offline behavior is therefore NOT COVERED unless the project gives another method, and a slow save is made with a `window.fetch` wrapper (checks G.4 and H.1). If the framework does not use `window.fetch`, the wrapper never sees the request; report BLOCKED, not PASS. **(re-check)**
11. **There is no reduced-motion emulation.** `emulate` has no such option. Read the stylesheet's `prefers-reduced-motion` rules and record the live behavior as a declared residual.
12. **`emulate` reloads and resets things.** A viewport change reloads the page and drops anything injected on `window` (wrappers, observers). Setting `colorScheme` alone drops an earlier viewport override, so apply the viewport again. `colorScheme` changes nothing for an app that sets its own theme: switch it through the app's control or its stored value.
13. **`resize_page` cannot shrink the window below about 500 px.** Use `emulate` with `390x844x3,mobile,touch`. Measure overflow against `document.documentElement.clientWidth`, not `window.innerWidth`: mobile emulation widens `innerWidth` to fit overflowing content, so a probe against it passes while the page scrolls sideways.
14. **Paths must sit under the OS temp directory** (`$TMPDIR`; on macOS under `/var/folders/`). On macOS `/tmp` and an agent scratchpad were refused; on Linux the OS temp directory is normally `/tmp`. A relative `take_snapshot` `filePath` once wrote into the repository root: give an absolute `$TMPDIR` path or none. `lighthouse_audit` needs its own `outputDirPath` per run, or reports overwrite each other. A trace file can hold private-looking values; keep it under `$TMPDIR` and delete it with the run.
15. **`get_network_request` prints the `cookie:` header in full.** Never call it after the session starts, on the handoff request or on any request after it. `fetch` cannot show `Set-Cookie`, so a session cookie's attributes are NOT COVERED (a seeded handoff also means the app never set that cookie). Request lists (`list_network_requests`) carry no headers and are safe.
16. **Field handling.** `fill` did not set a `<select>` by option text or value (focus it and press the option's first letter, or open a component library's combobox and pick by role). `press_key` with Control+A did not select input text (use `fill` to replace a value). Some component libraries render hidden `aria-hidden` inputs that produce "no label" noise in the issue list; read it before reporting it as an app defect.
17. **Waiting and navigation.** `wait_for` returns a full snapshot each time, so a long wait loop is expensive. A click that navigates returns after landing, so a flash of content between states needs a `MutationObserver` installed beforehand. The console and network lists reset on navigation; read them before navigating away, or use `includePreservedRequests`.

## Lighthouse

18. **What an audit sees is narrower than the page.**
    - It prints only counts and report paths; read `report.json` by script for the failing audit IDs and nodes.
    - An open dialog makes it audit the dialog alone (the page behind is inert), so pair every overlay run with a run of the bare page.
    - Hidden tab panels are not audited: run once per tab.
    - An empty store hides failures that data would show: run the final round on seeded data.
    - Navigation mode on a protected route can audit the "verifying" shield; use snapshot mode on the revealed page, and say which mode produced each result.
    - The audit reloads the page, so re-check the session afterwards.
    - A failed accessibility audit is an ISSUE. The agentic-browsing score reads 0 when any accessibility audit fails, and audits with weight 0 can be listed as failed while the score is 100: read the failed-audit list, not the score.

## Console and CSP

19. **Read the signed-out console before the header probes,** because every 4xx probe adds a console error. A caught `Function("")` probe (only if a project group adds one; no generic check does) produces a `kEvalViolation` issue: read its `sourceCodeLocation` before blaming the app; it is the probe's own.
20. **A redirect proven by `fetch` showed `redirected: false`.** Do not use `fetch` to prove a redirect; use `navigate_page` and `list_pages`. LCP on a route behind a shield is the placeholder; say so.

## Hydration

21. **A production-build React error #418 names no node.** Fetch the page with `cache: 'no-store'`, parse it with `DOMParser`, and multiset-diff the text nodes against the live DOM. Do not assume time zone is the cause before doing that.
22. **`requestAnimationFrame` may not fire in a hidden or covered Chrome window.** A check that depends on it (animation timing, a frame-based reveal) is BLOCKED if it never fires; do not read silence as a pass.
23. **A control hidden at a breakpoint needs that emulation to open.** Do not report it missing at desktop width, or the mobile menu as absent at 1280 px.

## Budgets and limiters

24. **Authentication limiters count successes** (a sign-in limit of five per minute is five total, not five failures). Group E to K timing and the dispatch split follow from this.
25. **Per-resource writer limiters** bound how many records one pass may create. Count the creates in groups C, F, G and H against it before dispatching.
26. **Background engines delay generated rows.** A scheduler that creates rows on a timer can make a "row appears" check flaky; wait for the marker, not a fixed delay.
27. **API-key limiters** (a key's per-minute or per-day count) are shared with the owner's real traffic if the key is real: use none, or a synthetic one.

## Launcher build review (see `references/launcher-contract.md`)

28. **The state root must not derive from an ambient `TMPDIR`:** `up` and `down` in different shells then name different directories, and `down` reports stopped while the server keeps running.
29. **Gates belong in tested helpers,** not in the entry point. Whitespace in a store URL, a missing preflight (health 503 after the store was already reset), a claim file without the identity and the child process groups, and a single-family loopback bind (another process holds the other family and sees the handoff token) were all found in review, not in testing.
30. **Bind a store fingerprint to the handoff,** and arm the handoff's expiry before seeding.
31. **`handoff` blocks until used,** so run it in the background and read its first stdout line. An unused URL keeps its port busy for about five minutes and `up` refuses to start meanwhile. `up` takes minutes (it builds): run it in the background or with an explicit 600000 ms timeout.

## Process

32. **The two-phase handoff came out of adversarial review.** No session exists until the browser has proved its allowlist (A.1). A launcher that mints the session first, then asks the agent to check, is the wrong order.
33. **A fix needs `down`, then `up`, then a new handoff.** Batch fixes between passes; each cycle costs a build and a handoff.
34. **Budget for accessibility rework.** The first full pass against a real app failed the accessibility criterion on every route and drove six fix waves. Plan the pass as the start of a loop, not the end of a task.
35. **Verify what an agent reports.** The browser-tester's report is evidence, not a verdict; the main thread re-reads the artifacts it cites, keeps its claims labeled `ran` / `read` / `inferred` / `unknown`, and writes no regression spec from an unreproduced finding.
