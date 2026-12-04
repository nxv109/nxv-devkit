---
name: test-pr-e2e
description: Check a frontend PR in a real browser and record a video and a screenshot per check item as evidence, using the project's local Playwright workspace (verify.playwright_dir, default e2e/; offers to create it from the plugin's template when missing). Reads what to check from the PR (its check sections, the linked issue) or the diff, runs on staging when the PR has reached the staging branch or on a local build of its head, shows a test plan for approval, reports the results, then asks whether to post an English result comment on the PR. Can also audit the changed pages for layout and accessibility across viewports. Sites come from `e2e:` in .claude/nxv-devkit.yml. Use whenever the user gives a frontend PR link and wants it tested, verified, checked on staging or locally, or wants evidence for it, e.g. "test this PR", "check PR 3161 on STG", "run e2e for the PR", "record video evidence for the PR", "verify this PR" — even if they never say "skill". Not for API-only PRs.
argument-hint: "<PR URL> [more PR URLs] [local|stg]"
---

# Test a frontend PR end to end

The check runs in the project's Playwright **workspace**: `verify.playwright_dir` of
`.claude/nxv-devkit.yml`, default `<project root>/e2e`. It stays on the developer's machine and is
never committed (it holds staging accounts and evidence). Its `README.md` explains the commands;
this skill drives them for one PR.

The flow has two stops where the user decides: the plan (step 4) and posting the comment
(step 7). Nothing runs before the plan is approved, and nothing is posted without a yes.

## Project settings

Load the project config (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`, section `e2e`):

- `e2e.sites`: the sites, each with its `repo`, `label`, `env_prefix` (env var names), `local_dir`
  (local checkout), `login`, `stg_hosts`. Without it, the project's own repo is the only site,
  served from the project root.
- `e2e.staging_branch` (default `staging`): a PR whose code is in it can be checked on staging.
- `e2e.local_port`: every site runs on that port locally, one site per run.
- `e2e.process_notes`: the team's own rules (site quirks, accounts, who reads the comment, hosts
  entries, data that must not be touched). Read it when set; where it differs, it wins.
- `language`: talk to the user in it (default: the user's language). Plan and result files are in
  that language; test titles and the PR comment are in English.

Scripts: `S=${CLAUDE_PLUGIN_ROOT}/skills/test-pr-e2e/scripts` (Python 3.9; reading the YAML config
needs PyYAML or ruby). The workspace needs Node ≥ 20.12 and pnpm. Never print the values of
`.env.*` files.

## Step 0 — Workspace (only when it is missing)

The collect script (Step 1) reports `workspace.ready`. When it is false, ask with AskUserQuestion:
create the workspace from the plugin's template at `workspace.dir` (Recommended) / stop. On yes:

```bash
python3 $S/init-e2e-workspace.py --dry-run     # show the user what will be created
python3 $S/init-e2e-workspace.py
cd <workspace> && pnpm install && pnpm exec playwright install chromium
```

It copies the template, writes `sites.json` and `.env.example` from `e2e.sites`, and adds the folder
to `.git/info/exclude` (it never overwrites an existing file). Then tell the user to create
`.env.stg` / `.env.local` from `.env.example` and fill in the URLs and test accounts themselves;
never write account values. Stop until they say it is done. A site whose login page is not
`/login` with `input[name="email"]` / `input[name="password"]` needs `login_form` in its config.
After any change to `e2e:`, run `init-e2e-workspace.py --refresh` (it only rewrites `sites.json` and
`.env.example`, and refuses a workspace that was not made from the template).

## Step 1 — Collect

```bash
python3 $S/collect-pr-test-context.py <PR URL or owner/repo#n> [...]
```

It prints JSON: `workspace` (`dir`, `ready`), `process_notes` (path or null), and per PR `site`, `site_label`, `local_dir`, `state`,
`base`, `head_sha`, `merge_sha`, `in_staging` (the PR's code is on the staging branch),
`suggested_env`, `check_notes` (`not_checked`, `how_checked`, `what_to_check`), `url_hints` (staging
URLs mentioned, with site and path), `paths_in_body`, `linked` (issues and PRs referenced, with
their bodies), `files`, `body`. Repos that are not a site come back in `errors`: tell the user they
are out of scope.

## Step 2 — Decide what to check

Take check items from the first sources that have them, in this order:

1. `check_notes.not_checked` — what the author could not check; often already written as staging steps.
2. `check_notes.how_checked` — browser steps the author ran locally, worth repeating on the target env.
3. `check_notes.what_to_check`.
4. The linked issue (`linked`): the reported problem and the expected behaviour.
5. The diff (`gh pr diff <n> -R <repo>`, non-test files): infer the screens and behaviours that
   changed. Mark every item from this source **(inferred)** so the user reviews it closely.

Turn each into a concrete item: start state (logged in or out, which account state), steps, and an
observable expected result (URL, text, heading). Leave out what a browser cannot show (unit test
results, code style) and put it under "Not checked" with the reason. Items that change state for
real — payment, cancelling a membership, deleting data, sending mail, editing the shared account —
are proposed only as "needs approval" items, because staging data and accounts are shared.

**UI audit (optional).** When the diff changes what a page looks like (styles, layout, markup of a
page or a shared component), also propose a UI audit of the pages that show the change: list their
paths. It screenshots each page at 360 / 768 / 1024 / 1440 / 1920 px and looks for horizontal scroll,
missing labels and alt text, focus that is invisible or hidden under a sticky bar, small tap
targets, low contrast, blocked zoom and animations that ignore reduced motion. It only loads the
page, scrolls and presses Tab (it clicks and types nothing), so it is safe on staging. Skip it for a
PR that changes only logic or copy.

## Step 3 — Site and environment

- Site: from the repo (`site`). `url_hints` confirm it and give paths.
- Environment: `stg` when `in_staging` is true; otherwise `local`, a build of the PR head. An
  explicit `local` / `stg` argument from the user wins. Say why in the plan, and remind the user
  that `in_staging` means the staging branch contains the code, not that the deploy finished.
- Local limits: every site runs on `e2e.local_port`, one site per run, and the local server is
  `http`, so behaviour tied to an `https` origin cannot be checked locally. A site without
  `local_dir` cannot run locally. The process notes may add more (hosts entries, API limits).
- Accounts: sites with `login` need `<env_prefix>_EMAIL` / `_PASSWORD` in `.env.<env>`. An item that
  needs a special account state lists that need in the plan; ask the user for the account or data
  rather than guessing. Never create a membership, purchase or subscription to make an item
  runnable.
- Never production. The workspace refuses a site URL whose host looks like production
  (`production-host-guard.ts`); set `E2E_ALLOW_HOST` only when the user confirms that host is not
  production. Never plan an item that submits wrong credentials to a shared test account: failed
  logins count toward its lockout for the whole team.

## Step 4 — Plan, then wait for approval

If `<workspace>/pr-checks/<site>-pr-<n>/plan.md` and `<workspace>/tests/<site>/pr-<site>-<n>.spec.ts`
already exist (an earlier run, e.g. one deferred until the PR reached staging), do not plan again:
show the existing plan with its status and last result, say what changed since (environment, PR
commits, accounts), and ask whether it still holds. Reuse the spec, editing it only for what the
user changes.

Otherwise write `<workspace>/pr-checks/<site>-pr-<n>/plan.md` (in `language`) and show it:

- PR link, title, site, environment and why, commit to check.
- A table: `#` · item title in English (it becomes the test title) · source (Not checked / How I
  checked / What to check / issue / inferred) · steps · expected result · data or account needed.
- "Not checked" items with reasons, and "needs approval" items.
- The UI audit pages, when proposed (Step 2), and why each one.

Numbering (`#`), so that the plan, the test titles, the evidence files and the PR comment line up
with the PR:

- When the items come from a numbered list in the PR body (the first source in Step 2 order that
  is a numbered list, e.g. "How to check on STG"), `#` is that list's step number. Say which list
  in the plan. Every step keeps its number, also the ones that cannot run: they are listed under
  "Not checked" with their number.
- Several items for one step: a letter for each, `01a`, `01b`. An inferred item that only checks a
  step more closely (same screen, same action) takes that step's number with a letter.
- A step that can be checked only in part: the item covers that part, and the rest is listed under
  "Not checked" with the same number.
- Items from other sources (issue, inferred, another section) continue after the last step
  (`09`, `10`, …); the comment lists them under "Also checked".
- No numbered list in the PR: number the items in plan order (`01`, `02`, …).

Then ask with AskUserQuestion: run the plan as is / edit it first / cancel. Apply edits and show
the plan again before running. With several PRs, present all plans together and run them one PR at
a time.

## Step 5 — Write the spec and run it

Read `references/writing-pr-specs.md` before writing the spec. In short: one file
`<workspace>/tests/<site>/pr-<site>-<n>.spec.ts`, one test per item titled `NN <English sentence>`,
`test` / `expect` imported from `../../evidence-test`. When selectors are unknown, run
`pnpm recon <site> <path>` (for local: `E2E_TARGET=local E2E_LOCAL_REPO_DIR=<worktree>` in front).

Run from the workspace, with a run id that ties the evidence to the PR:

```bash
RUN=pr-<site>-<n>-$(date +%Y%m%d-%H%M)

# staging
EVIDENCE_RUN_ID=$RUN pnpm test:stg --project=<site> pr-<site>-<n>

# local: build the PR head in a worktree, serve it, run, then remove the worktree
bash $S/prepare-pr-worktree.sh <local_dir> <repo> <n>          # prints WORKTREE=… HEAD=…
E2E_LOCAL_REPO_DIR=<WORKTREE> EVIDENCE_RUN_ID=$RUN pnpm test:local <site> pr-<site>-<n>
bash $S/prepare-pr-worktree.sh <local_dir> <repo> <n> --remove
```

UI audit, when the plan has it: same run id, same environment (for local, with the server of the
same worktree):

```bash
EVIDENCE_RUN_ID=$RUN pnpm ui-audit <site> /path /other-path                       # staging
E2E_TARGET=local E2E_LOCAL_REPO_DIR=<WORKTREE> EVIDENCE_RUN_ID=$RUN pnpm ui-audit <site> /path
```

Paths only (`/pricing`, not a full URL), no commas. It writes one full-page screenshot per viewport
to `evidence/<env>/<RUN>/<site>/ui-audit/<path>/` and the report (`report.md`, `report.json`) to
`ui-audit-output/<env>/<RUN>/<site>/<path>/`. The report holds console messages and request paths,
so it stays out of `evidence/` and is never shared. A finding never fails the run; a `page-load`
finding means the audit saw an error page or a redirect (an expired login), so fix that and rerun.

The worktree script refuses a `local_dir` that is not a clone of `<repo>`, copies the checkout's
local `.env*` files into the worktree, and installs dependencies with the lockfile's package
manager.

On macOS each evidence test opens a visible Google Chrome window and records it by window id (the
app running the tests needs the Screen Recording permission); tell the user before running so they
are not surprised. `E2E_RECORD=page` runs headless without the address bar, only when the user asks.

To run one item, filter by its title: `-g "04 Logged-out"`. The filter matches the full title
(`file › title`), so do not anchor it with `^`.

The local run fails fast if the port is busy; ask the user to stop that server rather than reusing
it, since it may be a different app. When the server is needed beyond the test run (logging in to
look up data first), start the site's dev command in the worktree yourself and run the tests with
`E2E_REUSE_SERVER=1`: it is the PR's own app, so reusing it is safe. Stop it afterwards.

When a test fails, decide which kind of failure it is before touching anything:

- **The spec is wrong** (selector, wrong path, missing wait): fix the spec and rerun, at most twice.
- **The page does not do what the item expects**: that is the result (❌). Keep the evidence and
  do not loosen the assertion.
- **The environment blocked it** (server down, CORS, missing account or data): the item is
  incomplete (⚠️), not a PR failure. Say what is missing.

## Step 6 — Report for review

Evidence is in `<workspace>/evidence/<env>/<RUN>/<site>/`: `NN_….png` and `NN_….mov` per item (the
Chrome window with its address bar; `.webm` of the page only when run with `E2E_RECORD=page`). Open
each screenshot (Read) and confirm it shows what the item claims before calling the item passed.

UI audit, when it ran: its findings are leads, not results. Read `report.md`, open the screenshot of
every High and Medium finding, and keep only what you can see or reproduce. Then dispatch
`nxv:ui-reviewer` with the report folder, the page URLs, the environment and the PR's changed files:
it judges the screenshots and the page on its own and tells which findings come from this PR and
which were already there. Act on its Blockers and High findings in the result; the rest is advice.

Write `<workspace>/pr-checks/<site>-pr-<n>/result.md` (in `language`: table of item, ✅ / ❌ / ⚠️,
evidence files, notes; then the UI audit findings, split into "from this PR" and "already there") and `comment.md` (English, exactly as in `references/comment-format.md`).
Show the user the result table, the evidence folder, and the full `comment.md`.

## Step 7 — Ask before posting

First check `comment.md` with
`python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <comment.md> --ban "Playwright,automated,e2e,headless,script,spec,test run,bot,AI"`
(the tooling words of `references/comment-format.md`; add any the process notes forbid). Fix every
FAIL; the rules are in `${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`.

Then ask with AskUserQuestion whether to post the result as a comment on the PR — options: post now /
edit `comment.md` first / do not post.

On yes: `gh pr comment <n> -R <repo> --body-file <workspace>/pr-checks/<site>-pr-<n>/comment.md`,
then give the comment URL and the list of which files go on which item: the user edits the comment
on GitHub and drags each file onto its Evidence line. GitHub accepts `.mov` and `.webm`; `pnpm to-mp4`
converts if mp4 is wanted (needs `brew install ffmpeg`).

Never edit the PR body or title, and never post anything other than this comment.

## Things that are easy to get wrong

- Share only `evidence/` files. `test-results/`, `playwright-report/`, `recon-output/` and `ui-audit-output/` can hold
  session cookies and unmasked account data.
- The comment must not reveal the tooling or the account (see the format reference).
- UI audit findings go into the comment only after you confirmed them on a screenshot, and only
  those that come from this PR. Never paste its console errors or request URLs into the comment,
  and never share `ui-audit-output/`: only the screenshots under `evidence/` go on the PR.
- `in_staging: null` means the compare API failed (a PR from a fork, whose head is not in the
  repo, is the usual cause); ask the user which environment to use. Check `state` and `draft` too:
  a closed, unmerged PR is usually not worth checking.
- Keep the spec after the run (the user wants to rerun checks later); remove only the worktree.
