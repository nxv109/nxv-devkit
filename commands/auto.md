---
description: Run a requirement brief to a built, reviewed and tested app with no questions on the way - spec, plan, build, review, test. Open points are decided and logged, independent tasks run in parallel, and actions git revert cannot undo are held for sign-off.
argument-hint: "[path to the brief or PRD] [what you did about held items, on a resume]"
disable-model-invocation: true
model: opus
effort: high
---

`/nxv:auto` is the unattended mode of the chain: one brief in, a built app on a branch out.
Typing it is the approval. `/nxv:spec`, `/nxv:plan`, `/nxv:build` and `/nxv:test` keep their own
stops; nothing here changes them.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `requirements.path`, `spec.path`,
`plan.path`, `base_branch`, `layers`, `agents.reviewer`, `agents.security` and
`verify.playwright_dir` refer to it.

## Rules of the run

1. **No question to the user** between the start checks and the final report: no
   `AskUserQuestion`, no "shall I", no turn that ends while a task is pending, running or
   unreviewed. Where a skill invoked here says ask, wait, confirm or present for review, settle
   the point per `${CLAUDE_PLUGIN_ROOT}/references/autonomous-decisions.md` and go on.
2. **Held actions are never done**, whatever the brief says: the list is in that file (deploy,
   destructive data changes outside a local database, real payments or messages, real secrets,
   push or PR, anything outside the repo). Build up to the action, park it, keep going elsewhere.
3. **Verification is not relaxed.** Every task gets a failing test first, a green suite and its
   own commit. Never delete, skip or weaken a test to get green. A check that did not run is
   written "not verified", never "OK".
4. **State lives on disk.** The run log and the plan are the run's memory. Update them before
   work that depends on them starts; after a compaction, read both again before the next step.
5. **The main session owns** the run log, the plan's checkboxes and the branch. Subagents never
   edit those and cannot spawn subagents, so every fan-out below starts here.

## 0. Start checks

The only stops are here, before anything is done.

- **Brief.** The path in `$ARGUMENTS`; none → glob `requirements.path` with `*` for `{slug}`.
  One match → use it. Several → the one whose folder holds an unfinished `auto-run.md`; else stop
  and list them. None → stop: say no brief was found and point to `/nxv:discover` or a path.
  Never invent a project. A PRD that is not in the kit's brief format is used as it is: its
  features are the Function List.
- **Run log:** `auto-run.md` in the brief's folder (template at the end). It exists and is not
  `finished` → resume from the first unfinished step. Text after the path in `$ARGUMENTS` says
  what the user did about Held or Needs rows: update those rows and unpark what they blocked.
  The held action itself stays with the user.
- **Git.** Not a repo → `git init`, commit the brief alone as the first commit. Uncommitted
  changes other than the brief → stop: the per-task commits must not absorb unrelated work. On
  `base_branch` → create `feat/<slug>`; on any other branch → stay on it.
- **Plan.** A file at `plan.path` with unchecked tasks that the run log does not name → stop: it
  is other work.

## 1. Decide the foundation

Read the whole brief. List every open point: Q&A rows that are not `Reflected`, Assumed items,
sections left empty, and what every feature leans on (stack, data model, sign-in, structure,
commands, test strategy). In an existing codebase the last group is read from the repo, not
decided. Settle each per the decisions file, write the run log, then write the foundation spec at
`spec.path` (`{slug}` = `<brief slug>-foundation`): the Tech Stack, Commands, Project Structure,
Code Style, Testing Strategy and Boundaries sections of the `nxv:spec-driven-development`
template. Commit both.

## 2. Spec every function

Every row of the Function List: Must, then Should, then Could. Won't and Out of Scope never. One
spec per function at `spec.path`. Two or more functions → one subagent each (`general-purpose`,
`model: opus`), at most 4 per turn, all Agent calls of a turn in one message. The brief for each:

- the brief's path, the function's row, the foundation spec, the run log (read only)
- follow Phase 1 of `nxv:spec-driven-development` and its template; in place of grilling rounds
  and the human confirmation, the decisions file; the Objective names the brief goal and function
- write only its own spec file; shared sections point to the foundation spec
- return: its decisions as rows, the count of acceptance criteria, anything in the brief that
  contradicts itself

Number the returned decisions, write them to the log, settle conflicts between specs, commit.

## 3. Plan

Invoke `nxv:planning-and-task-breakdown` over all the specs: one plan at `plan.path` (`{slug}` =
the brief's slug). Each task carries its spec, acceptance criteria, verification, Blocked by and
Files likely touched; the Dependencies table has waves. Run the skill's read-back against the
repo. Its "review with human" checkpoints become checks the run does itself (suite green, build
clean). Add the Held and Needs rows the tasks reveal to the log now. A `layers[]` entry with
`plan_with` is planned with those skills under the same rules. Commit the plan.

## 4. Build in batches

Repeat until no task can start:

1. **Frontier:** unchecked tasks whose blockers are all checked and that the log does not park.
2. **Batch:** frontier tasks with no file in common, at most 4. Then run
   `python3 "${CLAUDE_PLUGIN_ROOT}/lib/devkit/resources.py" "<repo root>"` and read `verdict`:
   - `ok` → the batch as picked.
   - `low` (memory or disk under 20% free) → remove leftover worktrees (step 6), run it again;
     still `low` → a batch of one.
   - `critical` (under 10%) → the same cleanup; still `critical` → a batch of one, noted in the log.
   - The script cannot run → at most 2 per batch, noted in the log.
3. **Where:** a batch of one runs in the checkout. Two or more → a worktree each:
   `git worktree add -b auto/<slug>/<task id> "$HOME/.cache/nxv-auto/<repo name>/<task id>" HEAD`
4. **One subagent per task**, all Agent calls in one message: `general-purpose`, `model: opus`
   when the task touches a sensitive area per
   `${CLAUDE_PLUGIN_ROOT}/references/model-escalation.md`, else `model: sonnet`. The brief:
   - the task and its acceptance criteria copied from the plan; its spec and the foundation spec
   - its working directory; every edit and command stays inside it. In a worktree, first install
     dependencies with the lockfile's package manager and copy the checkout's `.env*` files
   - `nxv:incremental-implementation` with `nxv:test-driven-development`: failing test, minimal
     code, full suite, build. A layer with `implement_with` uses that skill instead
   - one commit per `${CLAUDE_PLUGIN_ROOT}/references/commit-message.md`, staging only the files
     it touched; never the plan or the run log; never push
   - open points per the decisions file; a held action is parked, not done
   - return: the commit sha, tests added, the last lines of the suite and build output, its
     decisions as rows, what it could not do and why
5. **Still red:** one more subagent on `opus` with what was tried, once per task. Red again →
   park the task and everything blocked by it (a Parked row), drop its worktree, go on.
6. **Merge** the worktree commits in task order: `git cherry-pick <sha>`. A conflict →
   `git cherry-pick --abort` and run that task again alone on the new `HEAD`. Then
   `git worktree remove --force <path>` and `git branch -D auto/<slug>/<task id>` per task, and
   `git worktree prune` once.
7. **Check the batch yourself:** full suite and build on the branch, not from the reports
   (`${CLAUDE_PLUGIN_ROOT}/references/orchestration-patterns.md` → "Trusting a subagent's
   report"). Red → `nxv:debugging-and-error-recovery`, the fix test-first in its own commit; a
   failure proven at the merge base is recorded and passed. No fix → `git revert` the commit
   that broke it and park that task.
8. **Review** the batch (section 5). Then tick its tasks in the plan, add the batch row to the
   log and commit both.

## 5. Review each batch

The range is `HEAD` before the batch to `HEAD`. Only tests, copy or docs changed → skip, and
write `Review: skipped` with the reason in the batch row. Otherwise spawn `agents.reviewer` on
the range (`model: opus` when high-risk per the escalation file) and, in the same message,
`agents.security` when the batch touched a sensitive area. A layer with `review_with` uses that
skill for its files.

- Critical or Required within the batch → fix test-first, then re-review per "Re-review After a
  Fix" in `nxv:code-review-and-quality`, at most two rounds.
- After round two: a Critical still open → `git revert` the task's commits and park it; a
  Required still open → keep the code and carry the finding to the report.
- Optional or Nit → carried to the report, not fixed.

## 6. Test the whole

When no task can start: full suite and build once more. Then check what a user can see, each
spec's acceptance criteria on the running app. Web → Playwright (the browser MCP if connected,
else a temporary script in the scratchpad using the `playwright` package in
`<verify.playwright_dir>/node_modules`), one screenshot per criterion. A failing check becomes a
new task and goes through sections 4 and 5. A check that cannot run here (no browser tooling, a
device, an app that will not boot) → `not verified: <what>, <reason>` in the log. No UI →
`not verified: no UI`.

## 7. Report

Set the log's Status (`finished`, or `waiting` when Held, Needs or Parked rows remain) and commit
it. The final message, in `language`, written per
`${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`:

- the outcome: functions built out of the Function List, tasks done, tests added, branch, commits
- **Decisions:** the count, the few that steer the most, the log's path
- **Built without sign-off:** code in sensitive areas (sign-in, permissions, payment logic,
  migrations, personal data) with its files, to read before production
- **Held**, each with the command to run · **Needs from you** · **Parked**, each with what
  failed · **Not verified**
- next: handle Held and Needs, then `/nxv:auto <brief> <what you did>` resumes; `nxv:create-pr`
  opens the PR; `/nxv:ship` before production

## Run log template

```markdown
# Auto run: <slug>

Brief: <path> · Branch: <branch> · Started: <date> · Status: running | waiting | finished

## Decisions
| ID | Question | Decision | Why (decided as) | Affects | Cost to undo |

## Held
| ID | Action | Ready in the repo | Command to run | Blocks |

## Needs from you
| Item | Stand-in used | Where |

## Parked
| Task | What failed | What was tried | Blocks |

## Batches
| # | Tasks | Commits | Suite and build | Review |

## Not verified
```
