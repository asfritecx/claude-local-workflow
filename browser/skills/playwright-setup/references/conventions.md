# Playwright conventions

Generic lessons from real suites. A spec that breaks one of these is usually the flaky one. Read `docs/agent-knowledge/research/playwright-behaviors.md` for the version-specific facts behind several of them.

## Locators and waiting

- **Role and accessible name first** (`getByRole('button', { name: 'Save' })`), then label, then text, and a stable test id only when nothing semantic exists. A role locator that cannot find the control is often an accessibility defect: report it, do not work around it.
- **Never `waitForTimeout`.** Use auto-retrying `expect(locator)` assertions and `expect.poll` for non-DOM values. A fixed sleep is a race that passes on a fast machine.
- **Set up `waitForResponse` before the click** that triggers it (`const saved = page.waitForResponse(...)`, then click, then `await saved`). Registering it after the click misses a fast response.
- **Wait for the app's ready marker, not just navigation.** `goto` resolves on load; a framework app may still be hydrating or behind a shield. The marker is in the profile (section 5). A click before hydration is silently dropped.
- **Scope locators to a meaningful container** when several controls are mounted (a dialog, a row). Prefer a menu item's role and visible name over reconstructing a compound name.
- **Hold a route with a promise gate** to test a pending state, and release it in `finally`, so a failing assertion cannot leave the next test waiting behind it.

## Behaviors that surprise

- **Playwright disables the back/forward cache.** A history test needs at least two prior real navigations before `page.goBack()` re-requests a protected route; otherwise it can land on `about:blank` and never exercise the server guard. Real back/forward-cache behavior is a DevTools check (group K).
- **`aria-disabled` makes `click` retry until the timeout** (the action waits for "enabled"). Assert `toBeDisabled()`, or use `force: true` when the point is the guard in the handler. `hover` and `locator.press` do not wait for enabled.
- **Focus after a control becomes disabled moves asynchronously.** Assert with the polling `toBeFocused()`, never in the same tick.
- **Measure horizontal overflow as `scrollWidth <= clientWidth`** on `document.documentElement`, not against `innerWidth`; headless Chromium hides scrollbars, so do not depend on a gutter.
- **Time arithmetic belongs in SQL.** A "one hour ago" computed in JavaScript and passed as a `Date` parameter can be stored as local-naive time in a UTC-naive column: on a UTC+8 machine that is about seven hours in the future. Write the interval in the query.
- **Clock-driven tests:** `page.clock` and `runFor` when interval callbacks matter; arrange the poll before the deadline.

## Test structure

- **Independent specs.** Prefer a per-spec seeded context over numbered-file order. A spec that signs out leaves every later spec signed out if they share one saved state.
- **Decide how many tests share one login** before writing them. A sign-in limiter that counts successes (five a minute, for example) is a suite-wide budget. A helper that retries on the limiter's message needs a timeout above the window.
- **One reset per run,** in the setup project, and a per-spec reset only where a spec mutates shared rows. Never reset in a `beforeEach` across a suite that runs in parallel against one store.
- **`workers: 1` and `fullyParallel: false`** while one store backs the suite. Parallel workers need one store each.
- **Do not edit a spec during a sharded run.** The shards read the tree at different times; edit between runs.

## Proving an assertion can fail

- **Mutation-check by Edit:** remove or break the production code the assertion protects, rebuild, expect red, restore the edit. Never use `git stash`, `git checkout --` or `git restore` for this: a scoped stash reverts a file's entire uncommitted diff, including other work in it.
- A new spec's first run is red-then-green by construction, or it is not a proof.

## Failed-save and network probes

- Scope a fetch wrapper by method and path, leaving status reads and unrelated reads working. A global rejection counter is not an action-attempt counter.
- Prefer `page.route` over a `window.fetch` wrapper in Playwright: it intercepts at the network layer, survives navigation and needs no cleanup beyond `unroute`.
- Restore state (`unroute`, release gates) in `finally`, and reload before a clean-console assertion.
- Match the actual per-operation success text; a component's initial text and its text after a save can differ.

## Data and secrets

- Never type real personal or financial data. Use the canary format `CANARY-` plus 8 hex when a marker is needed.
- Never commit `playwright/.auth/`: it holds session cookies. Never print a cookie value in a spec's output.
- The suite's environment names are in the profile (section 13); values come from the inherited environment, never a file in the repository.

## Traces and reports

- `trace: 'on-first-retry'`, `screenshot: 'only-on-failure'`. Upload `playwright-report/` in CI with `if: ${{ !cancelled() }}`.
- A trace, a screenshot and a report can hold synthetic but private-looking values; keep them out of commits and knowledge notes.
