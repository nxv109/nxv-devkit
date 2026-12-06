---
description: Run TDD workflow — write failing tests, implement, verify. For bugs, use the Prove-It pattern. Then review, verify on Playwright/Simulator, open the PR and report the fix.
argument-hint: "[task to do | conclusion agreed in /nxv:bug-analyze: ticket ref, screen, environment, fix direction]"
---

Invoke the `nxv:test-driven-development` skill.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `layers`, `repos`, `pr.*`, `verify.*` refer to it.

`$ARGUMENTS` describes the work. When called from `/nxv:bug-analyze` it carries the
ticket ref, screen, environment and the agreed fix — use them as-is, do not
re-analyze the bug.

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

A changed file inside a `layers[]` entry with `gates` → "run the tests" means that layer's
gates per its doc — never ad-hoc commands, never a silent skip.

## After the tests are green — continue in this exact order

Full suite still red → prove whether the failure was there before this change, per "Red That Was
There Before" in `nxv:debugging-and-error-recovery`. Pre-existing and outside the files this change
touches → record it for the PR's Evidence and go on. Anything else, or the check could not run at
the merge base → STOP, tell the user, do not move on to the steps below.

### 1. Is a review needed

Judge it yourself on the current diff of the repo just changed (test files excluded).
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

Pick the platform by the bug's environment (the Environment field from `/nxv:bug-analyze` or the ticket):
- Desktop / tablet browser → **Playwright**: Chromium for Chrome·Edge, WebKit for Safari·iPad
- iOS / Android / WebView → **Simulator**: iOS Simulator (`xcrun simctl`), Android emulator (`adb`)

Ask with `AskUserQuestion`: "Verify the fix on <platform>?" — the option matching the environment
marked (Recommended), plus an option for the other platform and "Skip verify".

How to verify: re-run the exact Steps to reproduce on the fixed local build, compare against
Expected, take a screenshot as evidence.
- Playwright: browser MCP if connected; otherwise a temporary script in the scratchpad,
  using the `playwright` package installed in `<verify.playwright_dir>/node_modules`. Do not add
  a spec to the project's E2E suite.
- Simulator: screenshot with `xcrun simctl io booted screenshot <file>` or
  `adb exec-out screencap -p > <file>`.
- Missing tool / cannot boot → tell the user, do NOT record it as verified.

Result:
- **OK** → step 3
- **Fail** → go back to Prove-It with the case just found, then redo from step 1
- **User chose to skip** → step 3, state clearly "not verified"

### 3. Create the PR

Ask with `AskUserQuestion`: "Create the PR now?" — Create PR (Recommended) / Not yet.
Agreed → once per repo with changes (`repos` lists them in a multi-repo layout):

- **`pr.skill` set** → invoke it via the `Skill` tool with `pr.args` filled in: `{ticket}` = the
  ticket id, `{repo}` = the repo alias or dir, `{type}` = `fix` for a bug, else the change type.
- **Not set** → generic flow, following the project's own branch / commit / PR conventions
  (CLAUDE.md, CONTRIBUTING) when they exist:
  1. On the default branch → create a branch (`fix/<ticket>-<slug>` for a bug, `feat/…` otherwise).
  2. Stage only the files this change touched — never `git add -A`.
  3. Commit with a message per `${CLAUDE_PLUGIN_ROOT}/references/commit-message.md` that carries the ticket id.
  4. Push, then `gh pr create --base <base_branch> --title "<type>(<ticket>): <title>" --body-file <file>`;
     the body follows `${CLAUDE_PLUGIN_ROOT}/references/pr-body-template.md` — Summary as the
     smallest visual of the change, Evidence before / after (the step 2 screenshots and the
     Prove-It test red → green), Merge Danger (one-way or two-way door, blast radius) — and
     links the ticket. Before creating the PR, run the post-text check on the body file
     (`${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`) and fix every FAIL.

PR title and body are always in English, whatever `language` says; when `pr.skill` opens the PR,
check its text and rewrite it in English with `gh pr edit` if it is not.

The PR body must link the right ticket: a GitHub issue → `<owner>/<repo>#<n>` or its URL; a
Redmine ticket → its URL. If the PR skill wrote a different link, fix it with `gh pr edit`.

### 4. Report the fix

Bug fixes only: once the PR is created → invoke the `nxv:bug-report` skill via the `Skill` tool, without asking
again, `args`: `<PR link…> ticket:<ticket ref> [screen:<code>]`. `/nxv:bug-report` asks on its own
before posting to the ticket. Feature → stop after step 3.
