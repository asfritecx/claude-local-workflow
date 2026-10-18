# UI and browser testing

Installed with the browser-testing layer on the install date. These are generic lessons from live DevTools and Playwright passes. Re-inspect the current components, CSS tokens and installed UI library before relying on a historical selector or a contrast ratio. Project-specific traps go in the section at the end, not in the generic sections above it.

The project's own facts (origins, routes, headers, storage keys, limiters) live in `browser-testing-profile.md` beside this file. Tool and flag facts live in `docs/agent-knowledge/research/chrome-devtools-mcp.md`; Playwright behaviors in `docs/agent-knowledge/research/playwright-behaviors.md`.

## Which tool answers which question

- **Playwright** pins a behavior that must keep working: a regression spec, repeatable, in CI, across engines, with route-mocked failures, fixture-controlled server events, rate-limit and concurrency cases, and repeatable axe scans.
- **DevTools (the `devtools-test` pass)** finds what a script would not think to ask in real Chrome: console and CSP reports on every route, network origins, headers, client storage, emulated mobile, Lighthouse, and real back-forward-cache behavior.
- The handoff is **DevTools finds, Playwright pins.** A finding with a reproducible assertion becomes a *regression candidate* in the report; the main thread decides whether to write the spec. A DevTools pass does not replace the suite, and a green suite does not replace the pass. Details: `references/devtools-boundary.md` of the `playwright-setup` skill.

## Reusable lessons

- Content behind a loading or concealment shield can render inert at first. Mount-time focus and live-region announcements may be dropped until protected content is revealed. Wait for the profile's ready marker before a snapshot; query the current concealment state and use a bounded observer only when needed.
- A deferred focus action must recheck `document.activeElement` immediately before focusing. Treat `null`, `body` and `documentElement` as the "no meaningful focus" cases; do not steal focus after the user has moved elsewhere.
- Existing color combinations are precedents, not proof of contrast. Recompute against current tokens, in both themes, before reusing a ratio. A base status color can sit near 3:1 on white; keep text and fill colors as separate tokens.
- A framework router may keep a page's client-component state across search-param-only navigations, a push to the same page and a refresh, so `useState(prop)` never re-seeds. Key such state by the entity, or remount the component.
- A select component built from a library may expose combobox and option roles. A `<label for>` that matches only a `name` labels nothing. Confirm the accessible name in a snapshot first, scope locators to a meaningful container when several controls are mounted, and prefer a menu item's role and visible name over a reconstructed compound name.
- A history-invalidation flow (`location.replace`) needs at least two prior real navigations before `page.goBack()` can re-request a protected route. Otherwise the test may land on `about:blank` and never exercise the server guard. Playwright disables the back/forward cache, so a Playwright back-navigation never proves real restore behavior; claim it from DevTools only when `pageshow.persisted` was observed.
- A component library may render hidden `aria-hidden` inputs (switches, selects), and a DOM probe for unlabelled inputs counts them. Exclude them before calling a field unlabelled, and re-check against the library's installed source.
- A JSX `<title>` with several children can hydrate wrongly (the server renders it empty and the browser throws a minified error). Production builds name no node: fetch the page with `cache: 'no-store'`, parse it with `DOMParser`, and diff the non-script text nodes against the live DOM as multisets. A locale-dependent date format in a server component can pass in one month and fail in the next.
- A scheduler that generates rows on a timer, or a limiter on a resource's writes, makes "the row appears" checks flaky: wait for the marker, and count writes against the limiter before a pass.

## Playwright harness (generic)

- A numbered spec order that depends on a shared storage-state session is fragile: one spec that signs out leaves every later spec signed out. Prefer per-spec seeded contexts, or have any spec that changes the session seed its own.
- A shared in-memory limiter (sign-in, unlock, setup) is keyed by user and counts successes. A suite that exceeds it meets a "too many attempts" message; decide how many tests share one login before writing them, and give a helper that retries only while that message is visible a timeout above the window.
- A reset that truncates every table also empties rows that only a migration inserts. Re-insert them in the same transaction as the truncate, and keep the table list in sync with the schema.
- A reset helper that deletes a cwd-relative file must run with cwd at the tree the server was started from (see `references/launcher-contract.md` of the `devtools-test` skill, the cwd trap).
- For clock-driven polling tests, use `page.clock.runFor` when interval callbacks matter, and release any held route in `finally`. Locator assertions can wait behind a held document navigation; sample state through a binding in the old document.
- Scope a failed-save fetch probe by method and path so status reads and unrelated reads keep working. A global rejection counter is not an action-attempt counter. Restore `fetch` and reload before clean-console checks.
- Keep Lighthouse viewport metadata separate from manual viewport measurements. A passing audit must not be attributed to a different width without evidence.
- Match the actual per-operation success text; a component's initial ref text and its text after a save can differ.

## Live-browser pass

- Claim real back/forward-cache acceptance only when `pageshow.persisted` was actually observed.
- A stack that serves a development or standalone build differs from what a container runs; say which build the pass saw (profile section 12).
- Lighthouse audits only what is rendered: with a dialog open it covers the dialog alone, and a state that needs data is invisible on an empty store. Run the last accessibility round on seeded data and audit the base page and each overlay separately.

## Project findings (append here)

Add each project-specific trap with its date, the file it touches and how it was verified. Do not copy a claim from another project without re-checking it.
