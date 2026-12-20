# AIDD flow with nxv-devkit

## In short

AIDD (AI-driven development) in this project is a chain of `/nxv:*` commands: clarify the requirement → spec → plan → build → test → review → ship. The AI does the work between steps; at each stop a person reads the result and says "yes" before the chain moves on. Two side flows run next to the main chain: a **bug reported by QA** (`bug-analyze` → `test` → `bug-report`) and a **change request from the customer** (`cr`). Everything the flow produces lands in the project's `docs/`: the brief in `docs/requirements/`, the spec in `docs/specs/`, the plan in `docs/plans/`.

## 1. The flow at a glance

```mermaid
flowchart TD
  A["Customer requirement, still vague"] --> B["/nxv:discover<br/>brief"]
  B --> C["/nxv:spec<br/>spec"]
  C --> D["/nxv:plan<br/>plan"]
  D --> E["/nxv:build<br/>code + tests, one commit per task"]
  E --> F["/nxv:test after-build<br/>review, verify, open PR"]
  F -.->|"before production"| G["/nxv:ship<br/>GO / NO-GO"]
  Q["QA reports a bug"] --> H["/nxv:bug-analyze<br/>analysis, no fix yet"]
  H --> I["/nxv:test<br/>red test, fix, green test, PR"]
  I --> J["/nxv:bug-report<br/>report for QA"]
  R["Customer changes the requirement"] --> K["/nxv:cr<br/>analysis, no code yet"]
  K -->|"small"| I2["/nxv:test"]
  K -->|"large"| D
```

| Step | Command | Needs | Produces | Who signs off |
|------|---------|-------|----------|---------------|
| Clarify the requirement | `/nxv:discover` | The customer's requirement: pasted text, RFP, email, meeting notes | Brief (with questions for the customer) | Whoever runs the command, with an explicit "yes" before the brief file is written |
| Write the spec | `/nxv:spec` | The brief (if any) or a description of the feature | Spec | Whoever runs the command confirms before the next step |
| Break down the work | `/nxv:plan` | Spec | Plan: small tasks with acceptance criteria and dependency order | Whoever runs the command reads the plan (this step is read-only, no code is touched) |
| Build | `/nxv:build` (one task) or `/nxv:build auto` (the whole plan) | Spec and plan | Code, tests, one commit per task | With `auto`: one approval of the plan, then it stops only on a problem (see section 4) |
| Run the whole chain unattended | `/nxv:auto` | The brief or a PRD | Specs, one plan, code and tests on a branch, and `auto-run.md` beside the brief: every decision made alone, held actions, parked tasks | Typing the command is the approval. Nobody signs off on the way; a person reads the report and runs the held actions (see section 4) |
| Verify and open the PR | `/nxv:test after-build` | The commits made by `build` | Review, verification screenshots from Playwright / Simulator, PR | Whoever runs the command answers two questions: where to verify, and whether to open the PR |
| Review on its own | `/nxv:review` | Staged changes or recent commits | Review report: Critical, Required, Optional, Nit | Whoever runs the command decides what to fix |
| Decide before production | `/nxv:ship` | The current change | A GO or NO-GO decision with a rollback plan | Whoever runs the command; a Critical finding means NO-GO by default unless they accept the risk |
| Analyze a bug | `/nxv:bug-analyze` | The QA bug ticket | Analysis: scope, spec cross-check, reproduction on the app, cause or hypotheses, fix proposal | Whoever runs the command signs off each point of the numbered list |
| Fix the bug | `/nxv:test` | The conclusion from `bug-analyze` | A test that reproduces the bug (red), the fix, a green test, PR | Whoever runs the command confirms: where to verify, whether to open the PR |
| Report to QA | `/nxv:bug-report` | The PR or the fixed ticket | Four-section report: Cause, Solution, Impact range, PR; posted to the ticket | Whoever runs the command confirms before it is posted |
| Change request | `/nxv:cr` | The text of the CR | A "before and after" table on the spec, impact range, size small or large | Whoever runs the command signs off; only then is the spec changed and a row added to `Change History` |

The other commands (`code-simplify`, `webperf`, `handoff`, `retro`) and the release and e2e skills: see the [README](../README.md).

## 2. Which command, when

| Situation | Type | Why not another |
|-----------|------|-----------------|
| The customer sends a requirement that is still vague: no clear goal, users or scope | `/nxv:discover` | `spec` is only for when goal and users are already known |
| You know what to build, there is no spec yet | `/nxv:spec` | |
| A spec exists, there is no task list yet | `/nxv:plan` | |
| A plan exists, time to build | `/nxv:build` or `/nxv:build auto` | `build auto` requires a spec; without one it stops and tells you to run `/nxv:spec` |
| A brief exists and nobody will be there to answer questions | `/nxv:auto` | The other commands stop for a yes; `auto` decides open points itself and logs them. Not for a brief whose open questions only the customer can settle and that are costly to get wrong |
| Built, now verify and open the PR | `/nxv:test after-build` | Not plain `/nxv:test`, which would write the tests again from scratch |
| QA reports a defect | `/nxv:bug-analyze` | No fix yet; first find where the defect is and whether QA misread the spec |
| The spec already says the new behavior and the code does not do it | `/nxv:bug-analyze` | This is a bug, not a CR |
| The spec is silent on it, or says something different from what the customer now wants | `/nxv:cr` | This is a CR: the spec itself has to change |
| A CR, but there is no spec | `/nxv:spec` or `/nxv:discover update` | `cr` stops and points to these two |
| A bug is fixed and QA must be told | `/nxv:bug-report` | |
| About to take a change to production | `/nxv:ship` | |

## 3. What each role does

The kit fixes only one role: **the person who signs off when a change must deviate from the spec** (`spec.owner_role`, default "spec owner"). The roles below list only what the commands actually ask for or produce.

**Dev**
- Runs the chain `spec` → `plan` → `build` → `test after-build`, and `bug-analyze` → `test` when there is a bug.
- Answers the stops: approving the plan, choosing where to verify, deciding whether to open the PR.
- When a fix has to deviate from the spec: stops, notes "CR owed" and hands it to the spec's signer.

**QA**
- When reporting a bug, gives six things: the ticket, the screen or feature, the steps to reproduce, what was seen, what was expected, the environment (device, OS, browser, screen size). A missing field is asked for by `bug-analyze`, never guessed.
- Reads the fix report on the ticket and retests exactly the points under "Impact range". A point marked "(needs QA confirm)" is where the AI is unsure.
- Verification on a real device (for example iOS, Android, WebView) is done by a person; the kit never writes "tested OK" for something it did not run.

**BA / PM**
- The brief that `discover` produces already holds the list of questions for the customer. When the customer answers, bring the answers in with `/nxv:discover update`.
- The spec's signer (`spec.owner_role`) decides when a fix has to deviate from the spec; once confirmed, `/nxv:cr` writes the change into the spec.
- For a CR, whoever reads the `cr` analysis sees which spec lines change, which code, tests and data are affected, and the size, small or large. The kit does not estimate hours; people decide that.

## 4. Where the AI stops, and what it never does alone

The AI stops and waits for a person at these points:
- `discover`: before the final brief file is written, it needs an explicit "yes".
- `spec`: before moving on to the next step.
- `plan`: so a person can read the plan. If the plan file already holds unfinished tasks for other work, the AI asks before writing and never overwrites it.
- `build auto`: one approval of the plan; a hedged answer such as "looks reasonable" or "I guess" does not count. After that the AI stops only when a test cannot be made to pass, the spec is ambiguous, or a task is high-risk: permission or auth changes, destructive data migrations, payments, deploys, anything touching secrets, or anything that cannot be undone with `git revert`.
- `auto`: it stops only before starting (no brief, uncommitted changes, an unfinished plan for other work). After that it asks nothing: open points are decided and logged in `auto-run.md`. It never deploys, changes data outside a local database, makes real payments, touches real secrets, pushes or opens a PR; those are listed as held, with the command for a person to run.
- `bug-analyze` and `cr`: they end with a numbered list of points to sign off, each with the AI's recommended answer; "yes" accepts it.
- `test`: it asks before verifying on Playwright / Simulator and before opening the PR. If three hypotheses are ruled out and the bug is still unclear, it stops instead of fixing on a guess.
- `bug-report`: it asks before posting to the ticket.

The AI never does these alone:
- Write or change code in `bug-analyze` and `cr`.
- Change the spec before the person confirms (`cr` edits the spec only after a yes, and does not commit it: the change goes in the same PR as the code).
- Open a PR without asking, or change a ticket's status, assignee or any other field (it only adds a note).
- Write "tested OK" for a check that did not run: a missing tool or a build that would not boot is recorded as "not verified".
- Call `/nxv:plan` on the user's behalf after a large CR: only the user types that command.

## 5. One round, start to finish: fixing a bug

An illustration with invented values, not data from this project.

1. QA opens ticket `#123`: on the "Profile" screen, typing a duplicate name and pressing Save right away still saves. Expected: a duplicate-name error.
2. The Dev types `/nxv:bug-analyze #123`. The AI reads the ticket, quotes the spec line ("names must be unique"), shows that the duplicate check only runs when the field loses focus, and proposes a fix. It stops with 2 points to sign off.
3. The Dev answers "yes". The AI asks "Run `/nxv:test` to fix it now?"; the Dev chooses to run it.
4. `/nxv:test` writes a test that reproduces the bug (red), fixes it, gets the test green, runs the whole suite, decides whether a review is needed, asks about verifying on Playwright, and asks whether to open the PR.
5. Once the PR is open, `/nxv:bug-report` drafts the four-section report, the Dev approves it, and it is posted to ticket `#123`.
6. QA reads "Impact range" and retests the "Profile" screen and the other screens that share the name field.

## 6. This project's settings

This repo has no `.claude/nxv-devkit.yml`, so every value is the kit's default.

| Setting | Value (default) |
|---------|-----------------|
| `language` | the language of whoever runs the command |
| Where the brief is saved (`requirements.path`) | `docs/requirements/{slug}/brief.md` |
| Where the spec is saved (`spec.path`) | `docs/specs/{slug}/spec.md` |
| Where the plan is saved (`plan.path`) | `docs/plans/{slug}/plan.md` |
| Branch to compare against (`base_branch`) | `upstream`'s default branch when that remote exists, else `origin/HEAD`, then `main`, then `develop` |
| Tracker (`trackers.default`) | `github` |
| Who signs off a deviation (`spec.owner_role`) | `spec owner` |
| How PRs are opened (`pr.skill`) | not set: `/nxv:test` uses `gh pr create` |
| `layers` | none declared: every directory uses the same flow |

To change any of these, copy `templates/nxv-devkit.example.yml` to `.claude/nxv-devkit.yml` in the project and edit it; each key is described in the kit's `references/config-schema.md`.

---

Based on nxv-devkit 0.4.0, 2026-12-11. After updating the kit, regenerate with `/nxv:aidd-doc --force` (this replaces edits made by hand).
