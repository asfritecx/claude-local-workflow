# Chrome DevTools MCP server

Fetched 2026-09-30 from the project's GitHub docs and source (`main`) and the npm registry, with `chrome-devtools-mcp` 1.10.1 (published 2026-09-23) as the latest release. Every flag named here was also checked in the 1.10.1 tarball. On 2026-10-04 `npm view chrome-devtools-mcp version` still printed 1.10.1. The field observations marked "observed" come from two projects' live passes on 1.10.1 with Chrome 154, not from a run in this project. TTL 30 days (releases land about every two weeks).

Re-check `npm view chrome-devtools-mcp version` before relying on a flag or tool name. Docs on `main` can run ahead of the published version. A bump also means re-running the allowlist proof (check A.1) and every **(re-check)** item in `references/session-quirks.md` of the `devtools-test` skill.

## What it is

An MCP server that drives a live Chrome through Puppeteer and DevTools. The browser starts on the first tool call that needs it. Official support is Google Chrome and Chrome for Testing only. Node `^20.19.0 || ^22.12.0 || >=23`. In Claude Code, a server registered as `devtools-local` exposes its tools as `mcp__devtools-local__<tool>`; a permission rule `mcp__devtools-local` covers all of them.

## Tools (default set is 32)

Every page-scoped tool takes a required `pageId` (page-id routing defaults on). Get ids from `list_pages` or `new_page`.

- Input: `click`, `hover`, `drag`, `fill`, `fill_form`, `press_key`, `type_text`, `upload_file`, `handle_dialog`. Most take `includeSnapshot` (default false). `click_at` needs `--experimentalVision`.
- Navigation: `list_pages`, `new_page`, `select_page`, `close_page` (never the last page), `navigate_page` (url, back, forward, reload, ignoreCache, initScript), `wait_for` (text array, any match).
- Emulation: `emulate` (colorScheme, cpuThrottlingRate, geolocation, networkConditions including Offline (refused whenever a URL allowlist or blocklist is set: "Network throttling is not supported when network blocking (allowlist/blocklist) is configured", observed on 1.10.1), userAgent, extraHttpHeaders, viewport as `WxHxDPR[,mobile][,touch][,landscape]`), `resize_page`. On macOS, `resize_page` to 390 left `innerWidth` at 500 (window minimum); `emulate` viewport `390x844x3,mobile,touch` gave a true 390. Under mobile emulation, overflowing content widened `innerWidth` to 397 while `document.documentElement.clientWidth` stayed 390, so measure horizontal overflow against `clientWidth` (observed on 1.10.1, Chrome 154).
- Performance: `performance_start_trace` (reload, autoStop, filePath), `performance_stop_trace`, `performance_analyze_insight` (insightSetId, insightName).
- Network: `list_network_requests` (resourceTypes filter including `cspviolationreport`, paging, `includePreservedRequests` for the last 3 navigations), `get_network_request` (headers incl. Cookie and Set-Cookie, bodies inline or to a file; on 1.10.1 its output showed the request `cookie:` header value in full, so never quote it raw; whether `--redactNetworkHeaders` hides it without also hiding the `Set-Cookie` attributes is untested).
- Debugging: `take_snapshot` (a11y-tree text with per-element `uid`, docs say use the latest snapshot and prefer it over a screenshot), `take_screenshot` (uid, fullPage, png/jpeg/webp), `list_console_messages` / `get_console_message` (types include `error` and `issue`; uncaught exceptions and DevTools Issues are captured), `evaluate_script`, `get_css_styles`, `lighthouse_audit`, `take_heapsnapshot`.
- `lighthouse_audit`: fixed categories accessibility, seo, best-practices, agentic-browsing (no performance); device desktop (default) or mobile; mode navigation (default, reloads) or snapshot; json and html reports to `outputDirPath` or temp files.
- Flag-gated: memory analysis tools (`--memoryDebugging`), screencast (`--experimentalScreencast` plus ffmpeg), extensions, PWA (pipe connection only), WebMCP, third-party tools. `--slim` exposes only navigate, evaluate and screenshot.

The `devtools-test` skill pre-approves 27 of these (`allowed-tools`) and leaves out `drag`, `upload_file` and `take_heapsnapshot`, which a pass has no reason to use. That is a pre-approval list, not a restriction: the `mcp__devtools-local` permission rule and `browser-tester`'s `tools:` entry cover the whole server. What keeps those three tools out of reach is the `permissions.deny` entries merged from the settings snippet (`mcp__devtools-local__upload_file`, `__drag`, `__take_heapsnapshot`) plus `browser-tester`'s prose ban; whether the deny binds a subagent is an open item below.

## Flags

Names accept kebab or camel case.

- Launch and connect: `--headless`, `--isolated` (temporary profile, deleted on close), `--channel` (canary, dev, beta, stable), `--executablePath`, `--userDataDir`, `--viewport`, `--chromeArg`, `--ignoreDefaultChromeArg`, `--proxyServer`, `--browserUrl`, `--wsEndpoint`, `--wsHeaders`, `--autoConnect` (Chrome 144+), `--logFile`, `--config <json>`.
- `--acceptInsecureCerts`: ignores self-signed and expired certificate errors (default false).
- Category toggles: `--categoryInput|Navigation|Emulation|Performance|Network|Debugging|Memory` (default true, set false to drop tools).
- Privacy: `--no-usage-statistics` (also off if `CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS` or `CI` is set), `--no-performance-crux`, env `CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS` (update check queries the npm registry).
- Scoping: `--allowedUrlPattern` (Chrome 149+) and `--blockedUrlPattern` (URLPattern spec; regexp groups rejected), `--redactNetworkHeaders`, `--javascriptEvaluation=false`, `--filesystemRoot` (default OS temp directory; on macOS 1.10.1 accepted a `filePath` under `$TMPDIR` in `/var/folders/` and refused `/tmp` and an agent scratchpad as "not within any of the configured workspace roots"), `--allowUnrestrictedPaths` (deprecated in 1.10.1; use `--workspace=/`, the alias of `--filesystemRoot`).
- Default profile: `$HOME/.cache/chrome-devtools-mcp/chrome-profile` (channel name appended for non-stable). It is not cleared between runs and only one browser can use it at a time.

## Privacy and safety

- The README says the server exposes browser content to MCP clients, "allowing them to inspect, debug, and modify any data in the browser or DevTools".
- With no flags, usage statistics go to Google. The source suggests argument lengths and types plus an `is_localhost` boolean, not page URLs (transformation code only; sender not read).
- With no flags, `performance_stop_trace` queries the CrUX API for the trace's main-frame URL and insight URLs, so localhost URLs are sent (no field data will match).
- The persistent default profile keeps cookies, storage and service workers from earlier runs. `--isolated` prevents that.
- A remote-debugging port (`--browserUrl`) lets any local application control the browser.
- Network output includes Cookie and Set-Cookie header values unless `--redactNetworkHeaders` is set.
- Suggested launch args for a local synthetic-data app: `--isolated --no-usage-statistics --no-performance-crux`, plus `--accept-insecure-certs` when the app is served over HTTPS with an untrusted development certificate.

## The allowlist as configured here

The project's `.mcp.json` entry `devtools-local` pins 1.10.1 with `--isolated --no-usage-statistics --no-performance-crux`, one `--allowed-url-pattern` per origin the pass may reach, `about\:blank`, and `CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS=1`.

- **Exact-port patterns work.** `http://localhost:3000/*` was confirmed on the live server (Chrome 154): a `new_page` to `https://example.com/` was blocked and one to the allowlisted origin loaded. A Node `URLPattern` check agrees: it matches `http://localhost:3000/dashboard` and rejects `http://localhost:3001/x`, `https://example.com/` and a different local port. That is how the owner's real stack on a neighbouring port stays out of reach.
- **Wildcard ports also work, and are not recommended.** `https://localhost:*/*` is accepted, but it admits every local https port, so it cannot protect a real stack on another https port, and the A.1 reserved-origin probe cannot pass for an owner who runs one. Pin the https server to a fixed port and use an exact pattern.
- **Gotcha: escape the colon in `about\:blank`.** In JSON it is written `"about\\:blank"`. Unescaped, `about:blank` reads `:blank` as a named group, so the string is relative and `new URLPattern` throws; the server then fails every tool call with "Failed to construct 'URLPattern': A base URL must be provided for a relative constructor string" (observed on 1.10.1). `about\:blank` matches `about:blank`, and `about:blank` plus a fragment.
- **A blocked `new_page` still opens an `about:blank` tab.** It returns "Navigation to https://example.com/ is blocked by blocklist/allowlist rules".
- **Server name.** A project server and a same-named user-scope server were both spawned, and the unrestricted one answered (`https://example.com` loaded through `mcp__chrome-devtools__new_page`). This setup therefore names its server `devtools-local`, and every run begins with check A.1, which fails closed if anything else is answering. A distinct name rules out a user-scope server of the usual name, but not a stale or re-flagged process: the proof is per run.
- **Plain http.** With an http origin there is no certificate step and `--accept-insecure-certs` is not used. HTTPS-only behavior (HSTS, the `Secure` cookie attribute, the `__Secure-` and `__Host-` cookie prefixes) is not observable and goes under NOT COVERED.
- **Cookies in tool output.** `get_network_request` prints the `cookie:` header, so the skill forbids it on any request made after the session starts. `list_network_requests` and `fetch` through `evaluate_script` stay allowed.
- **File root.** The server refuses paths outside the OS temp directory, so agents write screenshots, traces and reports under `$TMPDIR`. `/tmp` and an agent scratchpad are refused.

## Observed on 1.10.1 (re-verify before relying on them)

- `emulate` with only `colorScheme` dropped an earlier viewport override (the page went back to 1200 wide). Apply the viewport again afterwards. An `emulate` viewport change also reloaded the page and dropped helpers injected on `window`.
- `emulate` `colorScheme` did not change an app that sets its own theme (stored in `localStorage` through a theme library); setting that value and reloading did.
- `take_snapshot` with a relative `filePath` wrote the snapshot into the repository root. Pass only a `$TMPDIR` path, or omit the argument.
- `fill` did not set a `<select>` by option text or by value. Focusing the select and pressing the option's first letter worked.
- `lighthouse_audit` in snapshot mode with a modal open audited only the dialog. Give each run its own `outputDirPath` under `$TMPDIR` and read failing nodes from `report.json` with a script.
- `requestAnimationFrame` never fired in the controlled window in one pass, probably because the Chrome window was hidden or covered (not confirmed). Check with `evaluate_script` racing a frame against a two-second timer. While it lasts, uid-based `click` and `fill` fail with "The element did not become interactive within the configured timeout", `take_screenshot` times out, and portalled menus and dialogs never mount (`aria-expanded` is true but no dropdown is in the DOM). `evaluate_script` with `element.focus()` followed by `type_text` or `press_key` still sends real key events. Report menu, dialog and screenshot checks as blocked instead of forcing them, and ask for the window to be brought to the front.

## Open items

- What Chrome does with `upgrade-insecure-requests` from a production CSP on an `http://localhost` page.
- Whether `--redactNetworkHeaders` on 1.10.1 hides cookie values while keeping the `Set-Cookie` attribute names. Until it is tested, `get_network_request` is never called on an authenticated request.
- Whether Lighthouse navigation mode audits a protected route before or after a shield reveals it.
- Whether wrapping `window.fetch` intercepts a framework's server-action requests.
- Whether Lighthouse makes any off-origin request.
- Whether the URL allowlist blocks requests started by page script (`fetch`, `sendBeacon`, WebSocket), `navigate_page` `initScript` and redirect hops, or only navigations. Only `new_page` navigation has been observed blocked; the `emulate` refusal while an allowlist is set hints at request-level blocking, which is an inference. Check A.2 carries an advisory page-script probe.
- Whether `upload_file` is bounded by `--filesystemRoot`, or can read any local path the browser process can.
- Whether a server-level name in `disallowedTools` or `permissions.deny` (`mcp__devtools-local`, `mcp__chrome-devtools`) binds subagents and tools loaded through `ToolSearch`. The shipped snippets use both; the setup smoke test (step 7) is what verifies them.
- Whether subagents see MCP tools through `ToolSearch` plus a server-level `tools:` entry. Observed once downstream: a `browser-tester` with `mcp__<server>` in its `tools:` did not have the DevTools tools in its direct list, loaded them through `ToolSearch`, and `list_pages` returned the main thread's page. Not asserted by the Claude Code docs; the fallback is the main thread running the catalog.

## Primary sources

- https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/README.md
- https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/tool-reference.md
- https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/configuration.md
- https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/docs/advanced-usage.md
- https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/CHANGELOG.md
- https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/src/tools/performance.ts (CrUX)
- https://github.com/ChromeDevTools/chrome-devtools-mcp/blob/main/src/tools/console.ts and src/collectors/PageCollector.ts (console, issues, uncaught errors)
- https://www.npmjs.com/package/chrome-devtools-mcp

Verification targets: `npx chrome-devtools-mcp@1.10.1 --help` against the flags above; the exact-port allowlist on the live server after any Chrome or server bump; the per-run server proof (`new_page` to `https://example.com/` and to the reserved origin must both return the allowlist block error before any session is handed over).
