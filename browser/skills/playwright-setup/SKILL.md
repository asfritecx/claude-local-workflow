---
name: playwright-setup
description: Set up a Playwright end-to-end suite in the current project, quickly and with the decisions made explicit (server launch, authentication, disposable-data latches, browsers, HTTPS, CI), and say where it stops and the Chrome DevTools pass (devtools-test) begins. Use when a project has a web UI and no Playwright suite yet, when asked to "set up Playwright", "add end-to-end tests", "add e2e", or when an existing suite needs the project's standard config, latches or CI job. Writes the config, an auth setup project, a smoke spec and the ignore entries from templates; installs exact pins verified with npm; runs the suite and expects green. Does not write feature specs.
argument-hint: "[setup]"
user-invocable: true
---

# Playwright setup: a suite that runs on the first try

`setup` is the only mode. It leaves the project with a green smoke run, a documented set of decisions and a CI job, not with a coverage claim. Feature specs are written afterwards, one at a time, from the conventions in `references/conventions.md`.

The main thread runs this skill. Delegate only reading (`code-digester`) and a final review (`code-reviewer`). A writer dispatch must follow the writer-brief rules in `.claude/rules/` (absolute paths, digested context, no per-agent memory directory, no stash or checkout).

## Before you start

1. Read `docs/agent-knowledge/engineering/browser-testing-profile.md` if it exists: section 13 holds the project's Playwright facts (command, config path, latches). If it does not exist, the browser layer is not installed; stop and say so.
2. Read `docs/agent-knowledge/research/playwright-behaviors.md` and `.claude/skills/playwright-setup/references/conventions.md` once. They are short.
3. Playwright's API moves. Before writing a config for a version you did not just install, fetch its current docs with the project's documentation tool (for example `npx ctx7 library Playwright "<question>"`, then `docs` with the resulting id, when the owner uses ctx7), rather than trusting memory or the templates alone. If no documentation tool is available, read the installed package's `types/test.d.ts` and say so in the report.

## Steps

### 1. Detect (read-only)

Record each answer with its source file, or `unknown`:
- package manager (lockfile), Node version (`engines`, `.nvmrc`, CI), framework and how the production build starts (`build` and `start` scripts);
- the origin and port the app serves on, and whether it is http or https;
- whether the app needs a database or other store, and how a test would reset it;
- how a user signs in (password, OAuth only, magic link, none) and any limiter on it;
- any existing Playwright config, `tests/` layout, `.gitignore` entries and CI workflow;
- whether `docs/agent-knowledge/engineering/browser-testing-profile.md` section 4 already names disposable-data latches (reuse them; never invent a second set).

If a Playwright suite already exists, stop after this step and report what differs from the decisions below; edit only what the owner approves.

### 2. Decide with the owner

Walk through `references/decisions.md`. Each decision has a default, a reason and the cases that change it. Ask the owner only where the default does not fit what step 1 found, and batch the questions. The decisions: server launch, authentication, disposable-data latches, browsers and where they run, HTTPS, CI. Record the command, config and support paths, latch names and browsers in the profile's section 13 as you go; the other answers (server launch, authentication, HTTPS, CI) have no profile slot, so keep them for the step 8 report.

### 3. Install, with exact pins

- `npm view @playwright/test version` and, if axe is wanted, `npm view @axe-core/playwright version`. Install those exact versions as dev dependencies with the project's package manager (no `^`). Versions verified when this skill was written: `@playwright/test` 1.63.0, `@axe-core/playwright` 4.13.0. Treat them as examples, not as pins.
- `npx playwright install --with-deps chromium` (add `firefox webkit` only if the decision says so). On a host where a browser cannot run, use the pinned container decided in step 2.
- Add the scripts: `test:e2e` (`playwright test`), and, when useful, `test:e2e:ui`. Do not change an existing script's meaning.

### 4. Write from templates

Fill `templates/*.tmpl` and write them to the project, replacing each `{{TOKEN}}`. The token table is in `references/decisions.md`. A token with no answer is a stop, not a guess. Remove a templated block when its decision says it does not apply, instead of leaving it commented out.

| Template | Writes | Notes |
|---|---|---|
| `playwright.config.ts.tmpl` | `playwright.config.ts` | Throws at load if the disposable-store variable is unset; `webServer` or an external launcher; setup project; `trace: 'on-first-retry'`; `retries` and `workers` for CI |
| `auth.setup.ts.tmpl` | `{{TEST_DIR}}/auth.setup.ts` | Seeds one session and saves `storageState`; the body is a stub for the project's own seed helper |
| `smoke.spec.ts.tmpl` | `{{TEST_DIR}}/smoke.spec.ts` | One signed-out and one signed-in assertion on role locators |
| `ci.yml.tmpl` | `.github/workflows/e2e.yml` | Only if the project uses GitHub Actions; adapt, do not overwrite an existing workflow |

Add to `.gitignore` (once each): `/playwright-report/`, `/test-results/`, `/playwright/.auth/`. `playwright/.auth/` holds session cookies; it must never be committed.

### 5. Run, expect green

Run the suite with the latch variables set to the disposable store (the profile's section 4). Expect the setup project and the smoke spec to pass. Read the failure before changing anything; do not raise a timeout to get green. If the suite needs the owner's environment (a database, a secret), stop and ask for it through the inherited environment or a sourced env file, never through a transcript.

### 6. Optional: axe

Only when asked. Install `@axe-core/playwright` (step 3), add one scan to the smoke spec per route, and keep the caveat from `references/a11y.md` in the spec's comment: an axe scan is a regression check, not a conformance claim.

### 7. CI

Use `templates/ci.yml.tmpl`. Required settings: `retries: CI ? 2 : 0`, `workers: 1` (one disposable store), `forbidOnly: !!CI`, `trace: 'on-first-retry'`, the HTML report uploaded as an artifact (`if: ${{ !cancelled() }}`), browsers installed with `--with-deps`. `references/ci.md` has the rest (services, caching, sharding).

### 8. Hand over

- Update the profile's section 13 (command, config and support file paths, latch variable names, browsers) and `docs/agent-knowledge/engineering/ui-and-browser-testing.md` if you learned a project-specific trap.
- Tell the owner what the suite does **not** cover and which `devtools-test` groups cover it (`references/devtools-boundary.md`).
- Report the green run's command and result verbatim, the pins installed, every decision taken and every template block removed.

## Rules for any later spec

Read `references/conventions.md` before writing one. The short form: role and name locators, no `waitForTimeout`, `waitForResponse` set up before the click, wait for the app's ready marker, release held routes in `finally`, do time arithmetic in SQL, prove a new assertion can fail (mutation check by Edit, never by stash), and do not edit specs during a sharded run.

## What this skill is not

- Not a test-writing skill for features.
- Not a replacement for a live DevTools pass, which covers headers, CSP reports, Lighthouse and real back/forward-cache behavior.
- Not an authorization to point a suite at a real database. The latches in `references/decisions.md` are mandatory; a project that cannot meet them has no end-to-end suite yet.
