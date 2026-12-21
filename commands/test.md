---
description: Run TDD workflow — write failing tests, implement, verify. For bugs, use the Prove-It pattern. Then review, verify on Playwright/Simulator, open the PR and report the fix.
argument-hint: "[task to do | conclusion agreed in /nxv:bug-analyze: ticket ref, screen, environment, fix direction, platforms to verify | after-build]"
model: sonnet
---

Invoke the `nxv:test-driven-development` skill.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `layers`, `repos`, `pr.*`, `verify.*` refer to it.

`$ARGUMENTS` describes the work. When called from `/nxv:bug-analyze` it carries the
ticket ref, screen, environment, the agreed fix and the **To verify** list — use them as-is, do not
re-analyze the bug.

## After `/nxv:build`: `$ARGUMENTS` starts with `after-build`

The code and its tests already exist, committed task by task. Do not write tests or code again:
1. **Scope** = the commits from the merge base with `base_branch` to `HEAD`. Read the plan at
   `plan.path` for the tasks they built and each task's acceptance criteria. Uncommitted changes
   outside the plan file → STOP and ask whether they belong to this change.
2. **Run the full suite once** on `HEAD`. Green → go straight to "After the tests are green"
   below. Red → apply its first paragraph as written.
3. The review in "1. Is a review needed" covers that range. For verify:
   - Platform: from the spec or plan (web → Playwright, mobile / WebView → Simulator); not stated
     → ask.
   - What to check: each task's acceptance criteria that a user can see, not bug repro steps. A
     failing check → fix it test-first as a new behavior below, commit, then redo from "1. Is a review
     needed".
   - Nothing user-visible (backend-only, no UI) → skip verify, record "not verified: no UI", go
     to "3. Create the PR".
4. **Create the PR:** the commits are already made, so step 3 commits nothing. The PR covers
   every task in the range; Evidence lists the verify screenshots and the tests the tasks added.
5. "4. Report the fix" does not apply.

## TDD loop

For new features, one behavior at a time (never all tests first, then all code):
1. Write one test for the next behavior (it should FAIL)
2. Implement the minimum code to make it pass
3. Refactor while keeping tests green, then repeat for the next behavior

For bug fixes (Prove-It pattern):
1. Write a test that reproduces the bug (must FAIL) — it asserts the Expected behavior from the
   ticket and fails with exactly the Observed symptom, not a nearby failure. When
   `/nxv:bug-analyze` left ranked hypotheses, the test targets the top one; still green → move
   to the next hypothesis, do not fix on a guess. Three hypotheses ruled out → STOP, change
   nothing, and hand over: each hypothesis with what ruled it out, the unchanged reproduction, and
   the files and logs already read.
2. Confirm the test fails, and keep that red output — the PR's "before" evidence
3. Implement the fix
4. Confirm the test passes
5. Run the full test suite for regressions

**Hard bug → diagnose on opus first.** This command runs on sonnet. When the bug qualifies under
`${CLAUDE_PLUGIN_ROOT}/references/model-escalation.md` (the Diagnosis row), spawn one read-only
`general-purpose` subagent with `model: opus` — before step 1, or once the first hypothesis in step 1
stays green. Brief: the ticket or the `/nxv:bug-analyze` conclusion, the reproduction, and the files
and logs already read. It returns ranked root-cause hypotheses with evidence, the test that would
reproduce the top one, and the fix direction, and edits nothing. Use its hypotheses as the ranked
list in step 1, then write the test and the fix here. Once per bug.

A changed file inside a `layers[]` entry with `gates` → "run the tests" means that layer's
gates per its doc — never ad-hoc commands, never a silent skip.

## After the tests are green — continue in this exact order

Full suite still red → prove whether the failure was there before this change, per "Red That Was
There Before" in `nxv:debugging-and-error-recovery`. Pre-existing and outside the files this change
touches → record it for the PR's Evidence and go on. Anything else, or the check could not run at
the merge base → STOP, tell the user, do not move on to the steps below.

### 1. Is a review needed

Judge it yourself on the current diff of the repo just changed (test files excluded). The current
diff is everything from the merge base with `base_branch` (its remote ref, e.g. `origin/main`, so
local commits on the default branch still count) to the working tree: commits on this branch plus
uncommitted changes (`git diff $(git merge-base <base> HEAD)`), never the
uncommitted part alone — work committed before this step must not pass as an empty diff.
Review is needed when at least one of the following holds:
- More than 1 source file changed, or more than ~20 source lines
- Touches shared code: a component / hook / store / util / service used by ≥ 2 screens
- Touches a sensitive area: auth · permission · API contract / response · migration /
  schema · upload / file · input validation
- The fix deviates from spec / design (CR owed) or is a workaround

Only tests, copy text, or one small isolated CSS tweak changed → skip.

Write 1 line: `Review: run — <reason>` or `Review: skipped — <reason>`. Review needed
→ invoke the `nxv:review` skill via the `Skill` tool right away, without asking (files inside a
`layers[]` entry with `review_with` → that skill reviews those files instead). With the result:
- Critical / Required within the fix scope → fix it, re-run the related tests, then re-review the
  fix per "Re-review After a Fix" in `nxv:code-review-and-quality`: only the files the fix touched
  and their callers, finding IDs kept, at most two rounds. Still blocking after round two → STOP
  and hand it to the user with what each round tried.
- Out of scope, or Optional / Nit → only list it for the user, do not fix

### 2. Verify on Playwright or Simulator

After `/nxv:build` (`after-build`), the platform and what to check are set in the section above;
this run list is for bug fixes and other tasks.

Build the run list:
1. The bug's own environment (the Environment field from `/nxv:bug-analyze` or the ticket), always
   first.
2. Each item of the **To verify** list in `$ARGUMENTS` (from step 7 of `/nxv:bug-analyze`), except
   one that repeats item 1. Items marked `Regression` are shared screens: their expected result is
   that they behave as before the fix, except the change the item says the fix makes there. No list (the task did not come from `/nxv:bug-analyze`, or it
   left none) → item 1 only.

Pick the tool per item by its platform:
- Desktop / tablet browser → **Playwright**: Chromium for Chrome·Edge, WebKit for Safari·iPad
- iOS / Android / WebView → **Simulator**: iOS Simulator (`xcrun simctl`), Android emulator (`adb`)

Ask with `AskUserQuestion`:
- One run → "Verify the fix on <platform>?", with the option matching the environment marked
  (Recommended), plus an option for the other platform and "Skip verify".
- More than one run → "Verify the fix on these <n> runs: <platform names, shared screens>?" with
  Run all (Recommended) / Bug's environment only / Skip verify.

How to verify: per run, on the fixed local build, run its steps (item 1: the ticket's Steps to
reproduce), compare against its expected result (item 1: Expected), and take a screenshot named by
platform as evidence (a `Regression` run: named by screen).
- Playwright: browser MCP if connected; otherwise a temporary script in the scratchpad,
  using the `playwright` package installed in `<verify.playwright_dir>/node_modules`. Do not add
  a spec to the project's E2E suite.
- Simulator: screenshot with `xcrun simctl io booted screenshot <file>` or
  `adb exec-out screencap -p > <file>`.
- A run that cannot happen here (real device only, iOS Simulator off macOS, no device or build,
  tool missing, cannot boot) → tell the user, do NOT record it as verified, keep it as
  "not verified: <device>, <reason>" and go on with the other runs.

Result, per run: OK, Fail or not run.
- **Any Fail** → go back to Prove-It with the case just found, then redo from step 1
- **All runs OK** → step 3
- **Some not run, or the user chose to skip** → step 3, state clearly "not verified" with that
  list

### 3. Create the PR

Ask with `AskUserQuestion`: "Create the PR now?" Options: Create PR (Recommended) / Not yet.
Agreed → once per repo with changes (`repos` lists them in a multi-repo layout):

- **`pr.skill` set** → invoke it via the `Skill` tool with `pr.args` filled in: `{ticket}` = the
  ticket id, `{repo}` = the repo alias or dir, `{type}` = `fix` for a bug, else the change type.
- **Not set** → invoke `nxv:create-pr` via the `Skill` tool with the same `args` shape as
  `pr.args`'s default (`{ticket} {repo} {type}`). It branches, commits, pushes, writes the body
  from `${CLAUDE_PLUGIN_ROOT}/references/pr-body-template.md` and runs the post-text check. Hand it
  the evidence in the conversation: the step 2 screenshots, the runs not verified with their
  reasons, and the Prove-It test red → green.
  It does not upload screenshots; its reply lists the files the user still attaches.

PR title and body are always in English, whatever `language` says; when `pr.skill` opens the PR,
check its text and rewrite it in English with `gh pr edit` if it is not.

The PR body must link the right ticket: a GitHub issue → `<owner>/<repo>#<n>` or its URL; a
Redmine ticket → its URL. If the PR skill wrote a different link, fix it with `gh pr edit`.

### 4. Report the fix

Bug fixes only: once the PR is created → invoke the `nxv:bug-report` skill via the `Skill` tool, without asking
again, `args`: `<PR link…> ticket:<ticket ref> [screen:<code>]`. `/nxv:bug-report` asks on its own
before posting to the ticket. Feature → stop after step 3.
