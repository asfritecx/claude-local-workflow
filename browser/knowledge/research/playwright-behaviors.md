# Playwright focus, disabled-state and scrollbar facts

Fetched 2026-09-30 from installed playwright-core 1.63.0 source (read), the Playwright actionability docs, WHATWG HTML PR 8392, the WebKit and Mozilla bug trackers, and third-party issue threads. Playwright 1.63.0 was checked as installed in a project's `node_modules`; `npm view @playwright/test version` still printed 1.63.0 on 2026-10-04. Browsers per playwright-core/browsers.json: chromium and chromium-headless-shell 153.0.8010.12, firefox 155.0, webkit revision 2359. No browser was run. TTL 30 days.

Re-read `getAriaDisabled` and the `click` wait-for-enabled path after any Playwright bump, before relying on this note. The version-specific facts below are the ones a bump changes.

## Disabled state in Playwright 1.63

- `getAriaDisabled(element)` is `isNativelyDisabled` OR `hasExplicitAriaDisabled`. The second needs an ARIA role in `kAriaDisabledRoles` (includes `button`) and looks up the parent chain for `aria-disabled` true or false. So a native button with `aria-disabled="true"`, or one inside an `aria-disabled="true"` ancestor, is disabled to `expect(...).toBeDisabled()` and not enabled to `toBeEnabled()`.
- `locator.click`, `dblclick`, `tap` and the other pointer actions that wait for enabled require the states visible, enabled and stable. On an `aria-disabled` button `click` keeps retrying until the action timeout. `force: true` skips the checks. `hover` does not wait for enabled.
- `locator.press` focuses the element and sends the key with no enabled check. `page.keyboard.press` has no element checks at all.
- The docs describe the `aria-disabled` case as "descendant of an element with aria-disabled=true"; the source also applies it to the element itself, for roles in `kAriaDisabledRoles`.
- A component library does not necessarily block click or key handlers on an `aria-disabled` or `data-disabled` button, and may render native `disabled` only from its own `disabled` and `loading` props. Guard in the handler, and read the library's source before asserting disabled-ness.

## Focus when a focused button becomes disabled

- HTML focus fixup rule: when the focused area stops being focusable, the viewport becomes focused. After whatwg/html PR 8392 (2023) the not-focusable case runs asynchronously during "update the rendering", with focus events; removal from the DOM is synchronous with no blur.
- Chromium: `activeElement` moves to `body` (documented for Chrome 84; current behavior inferred). Firefox: fixed in 110 (bug 1810077, 1740989); Playwright 1.63 ships 155, so expected to move to `body`. WebKit: focus fixup implemented (bug 237273); coverage of native `disabled` and the revision in Playwright's build were not confirmed.
- Do not assert same-tick behavior. Use the polling `toBeFocused`. To keep focus on a control that looks disabled, use `aria-disabled` without native `disabled`.

## Scrollbars in headless Playwright projects

- Chromium headless adds `--hide-scrollbars`, so no layout width is used and `innerWidth` equals `documentElement.clientWidth`. Add `ignoreDefaultArgs` for that flag to change it. A real Chrome window (the DevTools MCP) shows scrollbars, so the two stacks can disagree by a gutter.
- Firefox headless: third-party reports say scrollbars are hidden; a Mozilla bug has conflicting comments. Unverified for 1.63.
- WebKit: no evidence found.
- Do not depend on a scrollbar gutter or on `innerWidth > clientWidth`; measure at runtime and accept 0. Measure horizontal overflow as `scrollWidth <= clientWidth`.

## `webServer` reuse and environment (Playwright 1.63.0, read from `lib/runner/index.js`, `_startProcess`)

- With `reuseExistingServer: true`, the runner returns as soon as the configured `url` answers, without identifying what is serving it. A developer's own server on that port, connected to a real store, is silently reused.
- When it starts the command itself, the child's environment is `{...DEFAULT_ENVIRONMENT_VARIABLES, ...process.env, ...webServer.env}`: the server inherits the whole parent environment, and its working directory is the project root (or `webServer.cwd`). `webServer.env` adds to that environment; it does not replace it. A variable that must be absent has to be unset before the run, or overridden with an empty string.
- So the suite's latches (a dedicated store variable, a second latch) bound only what the config and the reset helper check; they do not isolate a reset that touches files relative to the working directory.

## Primary sources

- https://playwright.dev/docs/actionability
- https://html.spec.whatwg.org/multipage/interaction.html#focus-fixup-rule
- https://github.com/whatwg/html/pull/8392
- https://github.com/jsdom/jsdom/issues/3029
- https://bugzilla.mozilla.org/show_bug.cgi?id=1810077
- https://github.com/WebKit/WebKit/commit/71bc5343fd7bfd20cde526af2f9941b8ed980b6f
- https://github.com/microsoft/playwright/issues/4295
- https://github.com/microsoft/playwright-testing-service/issues/120
- https://bugzilla.mozilla.org/show_bug.cgi?id=1989011

Verification targets: a per-engine check of `activeElement` after disabling a focused button and of `innerWidth` minus `clientWidth` in the pinned browsers or container; confirm the WebKit revision covers native `disabled` in focus fixup.
