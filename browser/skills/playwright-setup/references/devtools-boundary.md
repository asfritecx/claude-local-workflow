# Playwright and DevTools: who does what

Two tools answer different questions. Use both, in this order for a UI change: Playwright pins the behavior the change must keep, the DevTools pass looks for what nobody wrote a spec for, and each DevTools finding that can be pinned becomes a Playwright spec.

| Question | Playwright | DevTools (`devtools-test`) |
|---|---|---|
| Does this flow keep working? (regression) | Yes: repeatable, in CI | No |
| Across Firefox and WebKit? | Yes | No: Chrome only |
| Route-mocked failures, server events controlled by a fixture | Yes (`page.route`, fixtures) | Partly: a `window.fetch` wrapper only |
| Rate-limit and concurrency cases | Yes | No |
| Repeatable accessibility scan | Yes (axe) | Lighthouse once per pass |
| Console errors and CSP violation reports on every route | Possible, rarely written | Yes (group B) |
| Response headers per resource class | Possible | Yes (group D) |
| Client storage and secret-shape probe | Possible | Yes (group E) |
| Network origins and telemetry canary | Rarely | Yes (group C) |
| Real back/forward cache | **No: Playwright disables it** | Yes (group K) |
| Real Chrome window, real scrollbars, emulated mobile | Approximate | Yes (group G) |
| Lighthouse audits (accessibility, SEO, best practices) and a performance trace | No | Yes (groups I, J) |
| Live screen-reader speech | No | No: manual checklist |

## The handoff

1. The DevTools report lists **regression candidates**: for each finding a spec could pin, the spec file, a test title and the assertion.
2. The main thread decides which to write, one at a time, each through `references/conventions.md`, and proves each can fail by mutation check.
3. A candidate the main thread cannot reproduce is not written. A finding is evidence, not a verdict.
4. A change that adds a new route, header rule, storage key or origin updates the profile (`browser-testing-profile.md`) in the same pass, so the next DevTools pass checks it.

## What neither covers

HTTPS-only behavior over an http stack, the container's bundle versus the served build, the authentication steps a seeded session skips, and live screen-reader speech. The DevTools report lists them under NOT COVERED every time.
