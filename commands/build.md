---
description: Implement tasks incrementally — build, test, verify, commit. Add "auto" to run the whole plan in one approved pass.
disable-model-invocation: true
model: sonnet
---

Invoke the `nxv:incremental-implementation` skill alongside `nxv:test-driven-development`.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `spec.path`, `plan.path`, `layers` refer to it.

## Modes

- **`/nxv:build`** — implement the *next* pending task, then stop (careful, one slice at a time).
- **`/nxv:build auto`** — generate the plan if needed, get a single approval, then implement *every* task without stopping between them.

`$ARGUMENTS` selects the mode. Treat `auto` (canonical) or `all` as autonomous mode; anything else (or empty) is the default single-task mode. Note: autonomous mode is not faster *per task* — it runs the same test-driven loop — it only removes the human stepping *between* tasks.

## Default: one task

Pick the next pending task from the plan. Then:

1. Read the task's acceptance criteria
2. Load relevant context (existing code, patterns, types)
3. Write a failing test for the expected behavior (RED)
4. Implement the minimum code to pass the test (GREEN)
5. Run the full test suite to check for regressions. A failure you believe was already there is
   proven at the merge base first ("Red That Was There Before" in `nxv:debugging-and-error-recovery`)
6. Run the build to verify compilation
7. Commit with a message per `${CLAUDE_PLUGIN_ROOT}/references/commit-message.md`
8. Mark the task complete and stop

**Hard task → implement on opus.** This command runs on sonnet. When the task qualifies under
`${CLAUDE_PLUGIN_ROOT}/references/model-escalation.md` (the Implementation row) — it touches a
sensitive area, or its test is still red after two fix attempts in steps 3-4 — spawn one
`general-purpose` subagent with `model: opus` for that task only. Brief: the task, its acceptance
criteria, and the files and patterns from step 2. It returns the failing test, the code and the
test output, and never commits or stages. Then run steps 5-7 here yourself. Still red after its
attempt → stop and report, as Autonomous step 6 says. Once per task; in `auto` mode it applies to
each task in turn.

## Autonomous: the whole plan (`/nxv:build auto`)

Use this once a spec exists and you want to collapse plan + build into one run. It removes the manual stepping between tasks — **not** the verification. Every task still earns a passing test and its own commit.

1. **Require a spec.** Look only for a spec at `spec.path`. A README or arbitrary doc does **not** count. If none exists, stop and tell the user to run `/nxv:spec` first — do not invent requirements.
2. **Establish a clean baseline.** Run `git status --porcelain`. If there are uncommitted changes outside the expected planning artifacts (the files at `spec.path` and `plan.path`), stop and ask the user to commit, stash, or confirm how to handle them. Autonomous per-task commits must not absorb unrelated local work, or the clean-rollback guarantee breaks.
3. **Plan if needed.** If there is no plan at `plan.path`, invoke `nxv:planning-and-task-breakdown` to generate one.

   **Layers with their own flow:** `/nxv:build` does not apply to a `layers[]` entry that sets `plan_with` / `implement_with` — plan and implement that layer with those skills. `/nxv:build` (including `auto`) never auto-commits for such a layer; its commits and PRs go through its own flow.
4. **Single checkpoint.** Present the full plan and wait for an unambiguous affirmative (e.g. "approve", "go", "yes"). Treat hedged responses ("looks reasonable", "I guess") as **not** approved. This is the only human gate — after approval, run autonomously. If you generated the plan file, commit it as a single preparatory commit now so it doesn't bleed into the first task's commit.
5. **Execute every task in dependency order.** Use each task's "Blocked by" list (older plans: "Dependencies"); if none is given, execute in the order the plan lists them. For each task, run the full default loop above (RED → GREEN → regression → build → commit → mark complete). Stage only the files that task touched plus its task-status update — never `git add -A` blindly — and make one commit per task so any point is a clean rollback.
6. **Stop and ask the user** (do not push through) when:
   - a test can't be made to pass or the build breaks without an obvious fix → follow `nxv:debugging-and-error-recovery`
   - the spec is ambiguous, or a task needs a decision the spec doesn't cover
   - a task is high-risk or irreversible — auth/permission changes, destructive data migrations, payments, deletions, deploys, anything touching secrets, **or anything you can't undo with `git revert`** → follow `nxv:doubt-driven-development` and get explicit sign-off before continuing

   After the user resolves a blocker, they re-invoke `/nxv:build auto` — it resumes from the next pending task.
7. **Summarize at the end:** tasks completed, tests added, commits made, and anything skipped, flagged, or left for the user.

Next step once every task is done: `/nxv:test after-build` — review, verify on Playwright / Simulator and open the PR, without redoing TDD. `/nxv:build` itself never verifies in a browser or opens a PR.

If any step fails, follow the `nxv:debugging-and-error-recovery` skill.
