# Playwright in CI

The template (`templates/ci.yml.tmpl`) is GitHub Actions. Another CI needs the same settings.

## Settings that matter

- `forbidOnly: !!process.env.CI`: a committed `test.only` fails the build.
- `retries: process.env.CI ? 2 : 0` and `trace: 'on-first-retry'`: a retry captures a trace, a first-try pass costs nothing.
- `workers: 1` while one disposable store backs the suite; raise it only with one store per worker.
- Reporter: `[['github'], ['html', { open: 'never' }]]` in CI, `list` locally.
- Install browsers with `npx playwright install --with-deps chromium` (the `--with-deps` flag installs system libraries on a clean runner). Cache `~/.cache/ms-playwright` keyed by the Playwright version only if install time hurts.
- Upload `playwright-report/` as an artifact with `if: ${{ !cancelled() }}`, so a failure still ships its evidence.
- Node version: match the project's `engines` and local runtime; set it explicitly.
- `timeout-minutes` on the job; a hung server must not hold a runner for six hours.

## A job that needs a database

1. Start it as a service container (or `docker run`) with synthetic CI-only credentials.
2. Wait for readiness (`pg_isready` or the equivalent) with a bounded loop that prints the container's logs on failure.
3. Migrate it with the project's own migration command.
4. Set the disposable-store variable and the reset latch (`decisions.md`, decision 3) in the job's `env`. They name the CI store and nothing else.
5. Run the suite.

## Sharding

`--shard=<n>/<total>` splits spec files across jobs. Each shard needs its own store. Do not edit specs while a sharded run is in flight. Merge reports with `npx playwright merge-reports` if a combined report is wanted.

## What CI does not do

It does not run `devtools-test`. That pass needs a real Chrome, an owner-approved MCP server and the main thread. A CI job may run a headless Lighthouse CLI against the same build, but it is a different tool with different results; do not report one as the other.

## Re-check

Action versions (`actions/checkout`, `actions/setup-node`, `actions/upload-artifact`) in the template were taken from a working workflow and move over time; check the current major versions before relying on them.
