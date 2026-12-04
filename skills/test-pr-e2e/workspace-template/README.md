# e2e — browser checks with video evidence

Playwright drives each site and keeps a video and a final screenshot per test as evidence, on two
environments: `stg` (staging) and `local` (a dev server of the frontend). The `nxv:test-pr-e2e`
skill created this folder from the plugin's template and uses it per PR.

This folder stays on this machine: it is listed in `.git/info/exclude` and never committed.

## Setup (once)

```bash
pnpm install
pnpm exec playwright install chromium
cp .env.example .env.stg     # staging URLs, test accounts, basic auth
cp .env.example .env.local   # local URLs (port from e2e.local_port) and dev accounts
brew install ffmpeg          # only to convert videos to mp4
```

- Never use production accounts. `.env.*` files are git-ignored here too.
- A `<SITE>_URL` whose host has `prod`, `prd`, `production` or `live` as a whole part
  (`prod.shop.example`, `shop-live.example`) stops the run. A host that only looks like production:
  `E2E_ALLOW_HOST=<that exact host> pnpm test:stg`.
- A site with an empty `<SITE>_URL` is skipped; a site that needs login is skipped (with a warning)
  until its account is set.
- Sites that need login log in once before the tests and reuse the session from
  `.auth/<env>/<site>.json`. The login form selectors come from `e2e.sites.<site>.login_form`.
- Recording the browser window (macOS) needs Google Chrome in `/Applications` and the Screen
  Recording permission for the app that runs the tests (System Settings → Privacy & Security →
  Screen Recording). The first run builds a small window-id tool into `.bin/` with `swiftc`.

The sites, locale, time zone, local port and dev command live in `.claude/nxv-devkit.yml` (`e2e:`)
of the project. After changing them, ask the skill to refresh the workspace: it rewrites
`sites.json` and `.env.example` only.

## Run

```bash
pnpm test:stg                                  # every site on staging
pnpm test:stg --project=<site>                 # one site
pnpm test:local <site>                         # local: one site per run, its dev server is started
pnpm test:local <site> tests/<site>/x.spec.ts --headed
```

- Locally every site uses the same port, so one site runs at a time.
- If the port is busy the run stops (another app could be recorded). Add `E2E_REUSE_SERVER=1` only
  when the server on that port is the right one.

## Look at a page first (recon)

```bash
pnpm recon <site> /path                        # staging
E2E_TARGET=local pnpm recon <site> /path       # local (starts the dev server)
```

Writes a full-page screenshot and the list of buttons, links and inputs to
`recon-output/<env>/<site>/<path>.png` and `.md`.

## Layout and accessibility audit

```bash
pnpm ui-audit <site> / /pricing                          # staging
E2E_TARGET=local pnpm ui-audit <site> /pricing           # local (starts the dev server)
```

Opens each page at 360 / 768 / 1024 / 1440 / 1920 px, takes a full-page screenshot per width, tabs
through the page at 1440 px and reloads it with reduced motion. Looks for horizontal scroll, images
without alt or size, buttons and fields without a name or label, invisible focus, focus hidden under
a sticky bar, tap targets under 24 px, low contrast (approximate), blocked zoom, missing `lang`,
heading order, endless animations, console errors and failed requests. It only loads, scrolls and
presses Tab; it clicks and types nothing. Pass paths, not full URLs, and no commas.

Screenshots go to `evidence/<env>/<run id>/<site>/ui-audit/<path>/`; the report (`report.md`,
`report.json`) goes to `ui-audit-output/<env>/<run id>/<site>/<path>/`, which is never shared because
it holds console messages and request paths. Findings are leads to confirm on the screenshot, not
verdicts.

## Evidence

```
evidence/<env>/<run id>/<site>/<test title>.mov   (.webm with E2E_RECORD=page)
evidence/<env>/<run id>/<site>/<test title>.png   (final screen)
```

- Every test is recorded, passed or failed. The recording is the Chrome window with its address
  bar; other windows on top are not recorded.
- `E2E_RECORD=page` runs headless and records the page only (no address bar). Off macOS this is
  always the mode.
- The login email is blurred in videos and screenshots; add other texts (a display name) to
  `<SITE>_MASK_TEXT`, comma-separated.
- `SLOW_MO` (ms) slows the actions so the video is easy to follow. `pnpm to-mp4` converts videos.
- Share only files from `evidence/`. `test-results/`, `playwright-report/`, `recon-output/` and
  `ui-audit-output/` can hold session cookies and account data.

## Writing a test

1. Check selectors with `pnpm recon <site> <path>` or `pnpm codegen <url>`.
2. Put the file in `tests/<site>/<name>.spec.ts`.
3. Import `test` and `expect` from `../../evidence-test`, not `@playwright/test` (that is what
   records the evidence).
4. After each navigation call `waitUntilSettled(page)`.
5. Split the steps with `test.step('...')`.
