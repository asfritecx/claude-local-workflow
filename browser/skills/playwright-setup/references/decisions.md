# Decisions and template tokens

Six decisions shape the suite. Each has a default, the reason, and what changes it. Take the default unless step 1 of the skill found a reason not to, ask the owner only about the rest, and write the paths, command and latch names into the profile (`docs/agent-knowledge/engineering/browser-testing-profile.md`, section 13, and section 4 for the latches); report the other answers in step 8.

## 1. Server launch

| Option | Use when | How |
|---|---|---|
| **`webServer` in `playwright.config.ts`** (default) | One process serves the app, against one disposable store. | `webServer: { command, url, reuseExistingServer: false, timeout, env }`. Playwright starts the server, waits for `url`, and stops it. Pass the store URL and every variable the app needs in `env`; pin the "no third-party sign-in provider" state by setting each provider's id and secret to the empty string. Build first (`npm run build && npm run start`) so the suite sees the production-mode build the pass will see. |
| **External launcher** | Several services, a copy of the tree, or a handoff session (the `devtools-test` launcher is one). | Omit `webServer`; set `use.baseURL` to the launcher's origin; the suite's `globalSetup` or the CI step runs the launcher's `up`, and `down` in a `finally`. Reuse the contract in `.claude/skills/devtools-test/references/launcher-contract.md`. |

`reuseExistingServer: false` is the template default: Playwright refuses to start when the port is busy, so a developer's running server (which may be connected to a real store) is never silently reused. Switch to `!process.env.CI` only after the owner confirms that server is the disposable stack, and say so in the report.

## 2. Authentication

| Option | Use when | Cost |
|---|---|---|
| **Setup project with `storageState`** (default) | The suite needs a signed-in user. | One `*.setup.ts` runs once, signs in or seeds a session, and saves cookies and storage to `{{AUTH_STATE_PATH}}`; the browser project depends on it. Specs start signed in. |
| **UI login with synthetic credentials** | Sign-in can be typed. | The setup project drives the real form once with a per-run synthetic account. Mind the sign-in limiter: it often counts successes. |
| **Seeded session** | Sign-in is OAuth-only or cannot be typed. | The setup project calls the project's own test helper to create a user and a session, then `context.addCookies(cookies)`. The helper is project code the suite owns; it must refuse to run without the latches of decision 3. |
| **None** | The app has no authenticated area. | Drop the setup project and `storageState` from the config. |

Specs that sign out, change the session, or exercise sign-in itself must not share the saved state: give them `test.use({ storageState: { cookies: [], origins: [] } })` or seed their own session. A spec that depends on a sibling's order is a defect.

## 3. Disposable-data latches (mandatory; there is no default-off)

The suite resets data. It must never be able to reset a real store by omission.

1. **A dedicated variable** (`{{STORE_ENV_VAR}}`) holds the disposable store's URL. The config **throws at load**, before any test or `webServer` starts, when it is unset. The suite never falls back to the application's own variable.
2. **A second latch** (`{{RESET_LATCH_VAR}}`) that must equal `"1"` is checked by the reset helper itself, so a stray import or a copy-pasted call cannot fire it.
3. Pin the store's **exact name, loopback host and an explicit port** in the helper, each as a constant in the helper's source (an allowlist of one, never a denylist of reserved ports), and prefer a positive marker that only the disposable store holds, checked before the first `TRUNCATE` (see `.claude/skills/devtools-test/references/launcher-contract.md`, section 5, for the marker and the parser traps). The config template's load-time check only proves the variables are set; it is not admission. Call the same admission helper from the config when the project has one.
4. Truncate with an explicit table list kept in sync with the schema, re-insert migration-seeded rows in the same transaction, and do time arithmetic in SQL.
5. **The cwd trap.** A reset helper that touches files (deletes `<cwd>/data/<file>`, clears a local cache directory) acts on the owner's real files when run from the repository, and the default `webServer` runs the server and the setup project with the repository as the working directory. Such a reset must refuse unless its cwd is an isolated copy (`.claude/skills/devtools-test/references/launcher-contract.md`, section 4). With the default `webServer`, the reset touches the database only; if the app also keeps state in files, use an external launcher (decision 1).

A project whose tests would write to a store but has no disposable one has no end-to-end suite yet: say so, and stop at step 2. A project with no store at all (a static or fully mocked front end) has nothing to reset: delete the block between `// BEGIN latches` and `// END latches` in the config, the `{{APP_STORE_ENV_VAR}}` line of `webServer.env` and the three store lines in the CI `env`, write `none: no store` in profile section 4, and say so in the report.

## 4. Browsers and where they run

| Option | Use when |
|---|---|
| **Chromium only** (default) | Starting out, or the audience is Chromium. The DevTools pass is also Chrome. |
| **Chromium, Firefox and WebKit** | Cross-engine behavior matters (focus, scrollbars, form controls). Install with `npx playwright install --with-deps chromium firefox webkit`. |
| **Pinned container** | The host cannot run the browsers (macOS needs this for Linux WebKit parity) or CI parity matters. Image `mcr.microsoft.com/playwright:v<version>-noble@sha256:<digest>`: take `<version>` from the installed `@playwright/test`, and resolve `<digest>` with `docker buildx imagetools inspect mcr.microsoft.com/playwright:v<version>-noble` at install time. Never copy a digest from another project. |

Headless Chromium adds `--hide-scrollbars`, so `innerWidth` equals `clientWidth`; a real Chrome window does not (`docs/agent-knowledge/research/playwright-behaviors.md`). Measure overflow as `scrollWidth <= clientWidth`.

## 5. HTTPS

- The default is plain http on `localhost`: nothing to configure, and HTTPS-only behavior (HSTS, `Secure` cookies, cookie prefixes) goes under NOT COVERED in the DevTools report.
- For an https development server with an untrusted certificate: `use: { ignoreHTTPSErrors: true }` in the config (local only; never in CI against a real host), and the DevTools allowlist pattern becomes `https://localhost:<port>/*` with the server pinned to a fixed port (never a wildcard port: it admits the owner's other https stacks).
- A trusted development certificate (for example one installed by the framework's own tool) needs neither; check that the browser, not just the OS, trusts it.

## 6. CI

- GitHub Actions: `templates/ci.yml.tmpl`. Another CI: keep the same settings (`references/ci.md`).
- Run the suite on every pull request and on pushes to the default branch. A job that needs a service (a database) starts it as a service container, migrates it, and sets the latch variables to synthetic CI-only values.
- Keep CI credentials synthetic and in the workflow file only when they cannot reach anything real; otherwise use CI secrets.

## Template tokens

Every `{{TOKEN}}` in `templates/` appears here. A token with no answer is a stop.

| Token | Meaning | Example |
|---|---|---|
| `{{TEST_DIR}}` | Directory of the specs | `./tests/e2e` |
| `{{BASE_URL}}` | The app's origin | `http://localhost:4310` |
| `{{START_COMMAND}}` | Build and start command for `webServer` | `npm run build && npm run start` |
| `{{SERVER_TIMEOUT_MS}}` | `webServer` readiness timeout in ms (builds can take minutes) | `240000` |
| `{{STORE_ENV_VAR}}` | Name of the disposable-store variable | `E2E_DATABASE_URL` |
| `{{APP_STORE_ENV_VAR}}` | Name of the variable the app itself reads for its store | `DATABASE_URL` |
| `{{RESET_LATCH_VAR}}` | Name of the second latch variable | `E2E_ALLOW_RESET` |
| `{{AUTH_STATE_PATH}}` | Where the setup project saves `storageState` | `playwright/.auth/user.json` |
| `{{SIGN_IN_PATH}}` | The sign-in route | `/login` |
| `{{EMAIL_LABEL}}` | The sign-in form's account field label | `Email` |
| `{{PASSWORD_LABEL}}` | The password field label | `Password` |
| `{{SUBMIT_NAME}}` | The submit button's accessible name | `Sign in` |
| `{{SIGNED_IN_HEADING}}` | A heading that only a signed-in page shows | `Dashboard` |
| `{{PUBLIC_PATH}}` | A public route for the signed-out smoke test | `/` |
| `{{PUBLIC_HEADING}}` | That route's heading | `Welcome` |
| `{{PROTECTED_PATH}}` | A protected route for the signed-in smoke test | `/dashboard` |
| `{{PROTECTED_HEADING}}` | That route's heading | `Dashboard` |
| `{{NODE_VERSION}}` | Node version for CI | `22` |
| `{{INSTALL_COMMAND}}` | Clean install command | `npm ci` |
| `{{STORE_URL_CI}}` | Disposable-store URL for the CI job (synthetic) | a loopback URL with CI-only credentials |

Credentials for the UI-login option come from `E2E_USER_EMAIL` and `E2E_USER_PASSWORD` in the environment: names only appear in files, never values. The account that `E2E_USER_EMAIL` names must exist in the disposable store before the first run (step 5 of the skill); if the project has no reset or seed helper that creates it, writing one is a project task to plan with the owner, not a template.
