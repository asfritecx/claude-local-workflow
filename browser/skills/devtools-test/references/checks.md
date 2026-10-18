# DevTools check catalog

This catalog does not depend on a runtime. Tool names are the Chrome DevTools MCP server's own (`take_snapshot`, `list_network_requests`, and so on). In Claude Code they are called `mcp__devtools-local__<tool>`.

Each check gives the action, the expectation and where the expectation comes from. The generic checks below take every project value from the **profile** (`docs/agent-knowledge/engineering/browser-testing-profile.md`), written here as "profile section N". Where an expectation has a source file, cite it. When code and this file disagree, the cited source wins; report the drift as a finding against this file or the profile. `<origin>` is the profile's app origin, from the brief.

**Limits of this stack.** Every report lists profile section 12 under NOT COVERED, plus live screen-reader speech and the session cookie's attributes.

**`get_network_request`.** It prints the request's `cookie:` header with its value. Every request made after the session starts carries the session cookie, so the tool is never called on the handoff request or on any request made after it. It is allowed only on requests made while signed out (A.2 to A.4 and the signed-out rows of D). After the handoff, read requests through `list_network_requests` (method, URL, status, type) and responses through `evaluate_script` with `fetch`. No check below needs a request body or a `Set-Cookie` header from an authenticated request.

**Tool limits of the pinned server** (details in `docs/agent-knowledge/research/chrome-devtools-mcp.md` and `references/session-quirks.md`):
- `emulate` refuses every `networkConditions` value, `Offline` included, while a URL allowlist is set. G.4 and H use page-level substitutes.
- `emulate` has no reduced-motion option. `prefers-reduced-motion` cannot be turned on; read the stylesheet rules instead and record the live behavior as a declared residual.
- `filePath` and `outputDirPath` must be inside the OS temp directory (`$TMPDIR`, or Node's `os.tmpdir()` when it is unset; on macOS under `/var/folders/`). On macOS `/tmp` and the Claude scratchpad are refused; on Linux the OS temp directory is normally `/tmp`. Give `take_snapshot` a `filePath` only under `$TMPDIR`, or omit it. Always pass an **absolute** path (in a subdirectory the brief names): a relative path resolves against the server's working directory, which is the project root, and a name such as `report.json` can overwrite a tracked file.
- To replace a field's value, use `fill`. `press_key` with Control+A did not select input text. `fill` did not set a `<select>` by option text or value; focus the select and press the option's first letter. A component library's own selects may be comboboxes, not `<select>` elements: open one and pick the option by role and name.
- `emulate` with only `colorScheme` drops an earlier viewport override. Apply the viewport again afterwards. A viewport change reloads the page and drops anything injected on `window`.

**Budget.** The profile's section 9 lists every limiter that bounds the pass. The catalog assumes one setup or sign-in (A) and at most two unlock cycles (F, K); leave the limiter's window between them, and stop BLOCKED on a refusal message.

**Passphrase and password fields.** Never press a show-password control before a snapshot or a screenshot: it would put the value into the evidence. On some forms that control is a Tab stop; tab past it.

## A. Baseline: server proof, signed out, then handoff

Checks 1 to 4 run in the first dispatch, with no session and no secret. The agent then returns `ready for handoff`. Checks 5 to 7 run after the main thread has sent the handoff URL or the credentials.

1. **Proof of the pinned server (every run, first browser action).** `new_page` to `https://example.com/`. **Expect** exactly the allowlist error, "Navigation to https://example.com/ is blocked by blocklist/allowlist rules" (an `about:blank` tab may still open). Only if that was blocked, `new_page` to the profile's reserved origin (section 1). **Expect** the same error text with that origin in it. Any other outcome is not a pass: an `ERR_CONNECTION_REFUSED` or a timeout from the reserved origin only means that stack is down, and reads as "blocked" even under an allowlist that admits it. If either one navigates, return BLOCKED immediately and close the page: a same-named user-scope server with a persistent profile and no allowlist is answering, and no session may be handed to it. If the second attempt fails with any other error, return BLOCKED too and ask the main thread to confirm the pattern list by reading `.mcp.json` and the server's flags (below); never ask for the owner's real stack to be started. Run nothing else, and do not ask for a handoff (`.mcp.json`; the allowlist section of `docs/agent-knowledge/research/chrome-devtools-mcp.md`). The main thread can also read the running server's flags with `ps -axo args= | grep '[c]hrome-devtools-mcp@'`: the project's process must show `--isolated`, `--allowed-url-pattern` and the pinned version.
2. `new_page` at `<origin>` plus the profile's public route, with no session. **Expect** the public page from section 5 (heading, ready marker) and none of the protected-area markers. **Advisory page-script probe:** on that page, `evaluate_script` with `fetch('https://example.com/', { mode: 'no-cors' })`. **Expect** a rejection (the request is blocked). If it resolves, the allowlist bounds navigations only, not requests started by page script: report it as an ISSUE against the research note's open item (it does not stop the run), and treat the allowlist as covering `new_page` and `navigate_page` only. Make no such request toward the reserved origin.
3. Navigate to the root and to each protected route in section 5 with no session. **Expect** each to end at the route the profile's routing map gives for the signed-out state.
4. Run `list_console_messages` with types `error`, `warn` and `issue`. **Expect** no errors and no issues. List any warnings. Then return the report so far, ending with `ready for handoff`.
5. First repeat the first attempt of check 1 (`new_page` to `https://example.com/`); if it navigates, close it and stop BLOCKED without using the URL or the credentials. Then `navigate_page` to the handoff URL from the main thread's message, once, as the first action after that re-check (or sign in once through the real form with the synthetic credentials from the main thread's continuation message). **Expect** the landing route the profile names (section 3). If it lands on the sign-in route or the navigation fails, the URL expired or was used: stop and report **without the URL** (say "the handoff URL", never its text). Run no signed-out check after receiving the URL.
6. Complete any post-sign-in state the profile lists (a setup form, an unlock form, a consent screen) through the real form with the per-run secret. **Expect** the signed-in landing route and a visible protected area.
7. Navigate to the root, to the public routes and to the sign-in route. **Expect** each to settle on the signed-in landing route. Repeat the console read of check 4.
8. **Protects:** the routing rules the profile cites (section 14), and the rule that a session is handed only to the pinned, allowlisted browser. State in the report which step of the real sign-in flow the session strategy skipped (section 12).

## B. Console and CSP on every route

For each route in the profile's route table (public routes in the state that shows them, protected routes signed in), navigate, wait for the ready marker, then:

1. Run `list_console_messages` with types `error` and `issue`. **Expect** none.
2. Run `list_network_requests` with resourceTypes `cspviolationreport`, and look for a `POST` to any report endpoint the profile lists (section 6: CSP reports, client-error reports). **Expect** none. The page should not violate its own policy, and a client error reporter posts only when a script error or an unhandled rejection happened; such errors are sent by `sendBeacon` or `fetch` and may never reach the console. Exclude only the probe you make yourself in D, and a client-error report seen while a `window.fetch` wrapper of G.4 or H.1 was installed. Read these requests from the list only (method, URL, status); never open one with `get_network_request`.
3. Open the overlays the profile lists (section 5) on the route and check 1 and 2 again: a dialog, a sheet, a popover, a delete confirmation, a menu. A strict CSP must still allow these portals.
   - **Open, never confirm.** Here and on every route, open overlays and tabs, then close them with Escape or Cancel. Never confirm or submit one in this group, and never activate anything on the profile's never-activate list (section 10).
4. Read `document.title`. **Expect** the title the profile gives per route, or the project's pattern. A title must never carry an account name, a user-entered value or the canary.
5. Visit each route the profile says must redirect or 404 (section 5). **Expect** the status or the final route it gives.
6. **Protects:** the CSP policy rule, ADR or source file the profile cites (section 14).

## C. Network origins and the telemetry canary

1. Throughout the pass, every request from `list_network_requests` must stay on `<origin>`. **Expect** no third-party or analytics host, no font CDN, no beacon other than the report endpoints in B, and no request to an identity-provider host the CSP merely names (the allowlist blocks it, and in this stack no provider is configured or reached).
2. Write a canary (profile section 8) through the flow the profile names, with synthetic values and the run's own data. A freshly reset store may need a prerequisite record first.
3. Search for the canary in every request URL from `list_network_requests` (with `includePreservedRequests`), every console message, `document.title`, `location.href`, and browser storage (group E). **Expect** it in none of them. Do not read any request or report body: that needs `get_network_request` on an authenticated request, which prints the session cookie. The report endpoints are covered by B.2 instead. The canary is expected in the rendered page (the new row) and nowhere else you can observe.
4. **Protects:** the privacy premise the profile cites (section 14): sensitive content must not leak through a URL, a log report or browser storage.

## D. Headers per resource class

Read response headers with `evaluate_script` and `fetch`:

```js
async (path) => {
  const r = await fetch(path, { cache: 'no-store' });
  return { status: r.status, redirected: r.redirected, headers: Object.fromEntries(r.headers) };
}
```

Never use `get_network_request` here once the session has started. The signed-out rows can run in the first dispatch, and there the tool is allowed. `fetch` cannot show `Set-Cookie`; that header is not inspected at all (last row). Compare with the sources named in profile section 6.

| Resource | Expect |
|---|---|
| Every path | The project's global security headers (profile section 6), and no `X-Powered-By` or other framework banner the project suppresses. |
| App route HTML | The profile's CSP: directive by directive, no `'unsafe-eval'` unless the profile says so, a nonce or hash that differs on every load (fetch twice and compare), and the report endpoints. |
| Any authenticated response | The cache rules the profile gives (usually `no-store`). |
| Static assets | The profile's static-asset rules. Record the `Cache-Control` value when the framework sets it, not project code. |
| Health route | The status and body the profile gives. |
| Session-state routes | The statuses the profile gives per state (signed out, locked, signed in), and a `cache-control` that contains `no-store`; record which value arrives. |
| A method the route must refuse | The status the profile gives (for example 404 or 405 on a GET to a sign-out route). |
| Report endpoints | The probe the profile gives; make it once and exclude it from B.2. |
| Manifest | 200, JSON, matching group H.3. |
| An unknown path | 404. |
| Session cookie | **Not inspected: NOT COVERED.** Do not read `Set-Cookie` on any app response: `fetch` cannot show the header, and `get_network_request` would print the session cookie. The only cookie check is group E's: `document.cookie` must not expose it. |

Report header values only. Never report a cookie value. **Protects:** the header and CSP rules the profile cites (section 14).

## E. Client storage

After sign-in, and again after the C and F flows, run `evaluate_script` with this function:

```js
async () => {
  const canary = /CANARY-[0-9a-f]{8}/;
  const secretLike = /\b[0-9a-f]{64}\b|[A-Za-z0-9+/_-]{43,}={0,2}/i;
  const values = [];
  const keys = { local: [], session: [] };
  for (const [name, store] of [['local', localStorage], ['session', sessionStorage]])
    for (let i = 0; i < store.length; i++) {
      keys[name].push(store.key(i));
      values.push(store.key(i), store.getItem(store.key(i)));
    }
  const cacheNames = await caches.keys();
  return {
    localKeys: keys.local, sessionKeys: keys.session,
    databases: await indexedDB.databases(), caches: cacheNames,
    workers: (await navigator.serviceWorker.getRegistrations()).map(r => r.scope),
    canaryInStorage: values.some(v => canary.test(v ?? '')),
    secretLikeInStorage: values.some(v => secretLike.test(v ?? '')),
    secretLikeInUrl: secretLike.test(location.href),
    cookieNamesVisibleToScript: document.cookie.split(';').map(c => c.split('=')[0].trim()).filter(Boolean),
  };
}
```

Do not wait on `navigator.serviceWorker.ready` when the project registers no worker: it would never resolve. Extend the regexes with the project's own secret shapes (profile section 7).

**Expect:**
- `localKeys` holds nothing outside the profile's allowlist (section 7). Each may be absent until its control is used.
- `sessionKeys`, `databases`, `caches` and `workers` match the profile (usually all empty).
- `canaryInStorage`, `secretLikeInStorage` and `secretLikeInUrl` are all false. A 64-hex string or a long base64 string in storage or the URL would be a key or a token.
- `cookieNamesVisibleToScript` does not include the session cookie's name. If the session was set by a harness (a seeded handoff), this proves the harness's HttpOnly pass-through, not that the app sets HttpOnly. Report it with that wording.

**Protects:** the storage and key-handling rules the profile cites (section 14).

## F. Flows by keyboard

Drive each flow in the profile's section 11 through the snapshot and keyboard tools (`press_key` Tab, Enter and Space where a user would). Use the pointer only where the spec does. Each flow names its owning spec or source; read it with a bounded read. Typical flows:

1. **Session lifecycle.** Lock or sign out and back in by keyboard; the passphrase or password field has focus on load.
2. **Create a record.** Open the add form or sheet, complete it by keyboard and save. Focus stays inside, Escape closes it, and focus returns to the control that opened it.
3. **Destructive confirmation.** Delete the record you created. The confirmation dialog traps focus, Escape cancels and returns focus to its opener, and confirming removes the row.
4. **Tabs and menus.** A tablist has exactly one selected tab with `tabindex="0"`; each tab's `aria-controls` names an existing panel. Try the arrow keys and report what they do rather than assuming.
5. **Notification or inbox surfaces,** if the project has them.

At each step:
- focus is visible and moves in a sensible order;
- dialogs and sheets trap focus and return it to their opener when they close;
- Escape closes menus, popovers, sheets and dialogs;
- the console stays clean and no report endpoint is hit (group B);
- a success message appears only after the save's response.

**Protects:** the accessibility and session rules the profile cites (section 14).

## G. Responsive and emulation

1. On every protected route, use `emulate` with the viewport `390x844x3,mobile,touch`. `resize_page` cannot shrink the window below about 500 px. **Expect** the project's mobile navigation and menus as the profile describes them. Do not press a sign-out control outside group K.
2. Run an overflow probe measured against `document.documentElement.clientWidth`:

   ```js
   () => {
     const cw = document.documentElement.clientWidth;
     const wide = [...document.querySelectorAll('body *')]
       .filter(e => e.getClientRects().length && e.getBoundingClientRect().right > cw + 1)
       .slice(0, 10)
       .map(e => ({ tag: e.tagName, cls: String(e.className).slice(0, 60), right: Math.round(e.getBoundingClientRect().right) }));
     return { clientWidth: cw, scrollWidth: document.documentElement.scrollWidth, wide };
   }
   ```

   **Expect** `scrollWidth <= clientWidth` and an empty `wide` list. Mobile emulation widens `window.innerWidth` to fit overflowing content, so a probe against `innerWidth` passes while the page scrolls sideways. Repeat at `320x700x2,mobile,touch` (the reflow width, and the equivalent of 400% zoom on a 1280 px window). Charts and wide tables are the likely offenders; a region that scrolls inside its own container (`overflow-x-auto`) is not page overflow.
3. Check both themes if the app has them. Find how the theme is stored (profile section 7) and switch with the app's own toggle, or set the stored value and reload: `emulate` `colorScheme` changes nothing when the app sets its own theme. Text stays readable and no control disappears in either theme. One screenshot of each to `$TMPDIR`. Then run `emulate` with `colorScheme` `light` and `dark` once and report whether anything changes; apply the viewport again after each, and clear the override with `auto`.
4. Slow save. `emulate` network throttling is refused under the allowlist, so use `evaluate_script` to wrap `window.fetch` so that non-GET requests wait, keeping the original function so you can restore it. With a wait of about 2.5 seconds, save a record. **Expect** the submit control to show its pending state and a loading message to appear. If the wrapper never sees the save's request (the framework may not use `window.fetch`), report the check BLOCKED rather than PASS.
   - **Declared side effect.** A wrapped `fetch` can leave a rejected promise unhandled, and a client error reporter may send it by `sendBeacon`. A client-error report seen while the wrapper is installed is attributed to the wrapper: record it, and do not count it as a B.2 ISSUE.
   - **Clean up.** Restore `window.fetch`, then reload the page, before any other check. Clean-console checks read only after that reload.

**Protects:** the responsive and accessibility rules the profile cites (section 14).

## H. Failed saves and the manifest

Many apps register no service worker and listen for no `online` or `offline` event. The pinned server refuses `emulate` Offline under its URL allowlist, so this group cannot take the browser off the network: real offline behavior is NOT COVERED unless the project's profile gives another method. It checks how a failed save behaves, and the manifest.

1. Wrap `window.fetch` so non-GET requests reject with `new TypeError('Failed to fetch')` and count the calls. Scope the wrapper by method and path so health and status reads keep working. Save a record. **Expect** the behavior the project's retry code defines (profile section 11): the number of attempts, the retry message and a final error message; nothing was saved. Restore `window.fetch` and reload.
   - **Never press an error message's "Retry" action:** it replays the save, and check 2 would then count a replayed row.
   - **Declared side effect,** as in G.4.
2. Save once more with the real `fetch`. **Expect** exactly one write request for that save in `list_network_requests` and one new row: no earlier attempt is replayed.
3. Fetch `<origin>/manifest.webmanifest` (or the profile's manifest path) and compare with the source: `name`, `short_name`, `id`, `scope`, `start_url`, `display`, icons, screenshots, shortcuts and any `share_target`. Fetch each icon and screenshot URL with GET; **expect** 200. Never POST a share target. When the project has no manifest, report this item `unknown` with what you searched.
4. Service-worker items are conditional: run them only when the profile or the storage probe shows a registered worker.
5. Storage stays as in group E.

**Protects:** the mutation and retry rules the profile cites (section 14).

## I. Lighthouse

Run `lighthouse_audit` on every route visited in the pass, for desktop and for mobile, writing reports to a per-run directory under `$TMPDIR`. Report the category scores and every failing audit ID per route and device. The tool prints only counts and report paths: read `report.json` by script for the failing audit IDs and nodes.

- A failing accessibility audit is an **ISSUE**.
- Navigation mode reloads the page, and a protected route may be concealed by a shield or a loading state until it reveals. Check that the result describes real content. If you cannot tell, run `mode: snapshot` on the revealed page as well, and say which mode each result came from. Use snapshot mode for an open dialog or sheet.
- An open dialog makes the audit cover the dialog alone, because the page behind it is inert. Pair every overlay run with a run of the bare page. Hidden tab panels are not audited: run once per tab.
- The audit sees only what is rendered. Run the final round on seeded data, not on an empty store.
- Best-practices, SEO and agentic-browsing results are advisory. The agentic-browsing score reads 0 whenever any accessibility audit fails, so read it only on a run whose accessibility score is 100. Audits with weight 0 can be listed as failed while the score stays 100: read the failed-audit list, not the score. Best-practices may flag plain HTTP; that is the stack, not the app.
- The audit reloads the page, so check afterwards that the session is still signed in.
- **Speech not verified.** Record live screen-reader speech as NOT COVERED, and give the owner a five-minute screen-reader checklist for the surfaces you visited: the heading and landmark order, each control's spoken name, role and state, the announcement of each status and alert message, focus on dialog open and close, and the toast wording.

**Protects:** the accessibility rule the profile cites (section 14): automated checks never substitute for the manual pass.

## J. Performance (advisory)

Navigate to the main signed-in route, then run `performance_start_trace` with `reload: true` and `autoStop: true`. Report the LCP and CLS figures from the trace summary. Then call `performance_analyze_insight` with an `insightSetId` from the summary's list and an insight name it highlights (for example `LCPBreakdown`), and report the top insight. This group is never ISSUES on its own, because local timings are not host evidence. CrUX is off through the server flags. If the LCP element is a loading placeholder, say so. A trace file can hold private-looking values: keep it under `$TMPDIR`.

**Protects:** no rule. It is advisory evidence only.

## K. Session lifecycle and back-navigation (optional; run last)

Run K only when the project has an authenticated area with a lock or sign-out. This group ends signed out. Real Chrome can restore a page from the back/forward cache, which Playwright cannot test because it disables that cache. Claim real back/forward-cache behavior only when `pageshow.persisted` was actually observed.

1. Open a second page at a protected route (same profile, so the same session) and wait for its content. In the first page go to two protected routes in turn, then lock (or sign out).
2. **Expect** the first page at the lock or sign-in route. Go back with `navigate_page`. **Expect** the same route again and no protected content shown.
3. Select the second page. **Expect** it to conceal and then leave the protected route, by whatever cross-tab signal the project uses (a `BroadcastChannel` hint, a storage event, a poll). A hint carries no authority; only the server's status answer reveals a page.
4. Sign in again once (one attempt; mind the limiter) and sign out. **Expect** the sign-out request in `list_network_requests` (read the list only; never open that request, it carries the session cookie), then the sign-in route. Go back. **Expect** the sign-in page again, no protected content, and the status route answering signed out. The second page must also leave the protected route.
5. A destructive action such as a restore from file is not part of this catalog.
6. **Protects:** the session-lifecycle rules the profile cites (section 14): stale decrypted or private content must never flash from the back/forward cache.

## Project groups

Groups L onward and any "declared residual" checks come from the profile's section 11. A project group states its action, its expectation, its source and its `Protects:` line in the same shape as above. A check the profile marks **declared residual** has no method on this stack: report it BLOCKED with the profile's reason, and never invent a step to turn it into a PASS.

## Keep in sync

Re-check this catalog when any of these changes: the server arguments in `.mcp.json` (the tool limits above follow from the URL allowlist); the launcher contract; the proxy or middleware; the profile's section 6, 7 or 9; or a tool behavior recorded in `references/session-quirks.md`. Project-specific expectations belong in the profile, not here.
