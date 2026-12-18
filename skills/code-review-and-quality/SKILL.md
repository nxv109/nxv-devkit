---
name: code-review-and-quality
description: Conducts multi-axis code review. Use before merging any change. Use when reviewing code written by yourself, another agent, or a human. Use when you need to assess code quality across multiple dimensions before it enters the main branch. Use when asked to review a diff or a pull request, even when the diff is pasted inline and the review looks quick to do from reading it.
---

# Code Review and Quality

## Overview

Multi-dimensional code review with quality gates. Every change gets reviewed before merge — no exceptions. Review covers five axes — correctness, readability, architecture, security, and performance — plus a separate **Spec axis**: does the change build what the ticket or spec asked for?

**The approval standard:** Approve a change when it definitely improves overall code health, even if it isn't perfect. Perfect code doesn't exist — the goal is continuous improvement. Don't block a change because it isn't exactly how you would have written it. If it improves the codebase and follows the project's conventions, approve it.

## When to Use

- Before merging any PR or change
- After completing a feature implementation
- When another agent or model produced code you need to evaluate
- When refactoring existing code
- After any bug fix (review both the fix and the regression test)

## The Five-Axis Review

Every review evaluates code across these dimensions:

### 1. Correctness

Does the code do what it claims to do?

- Does it match the spec or task requirements? (The Spec axis below checks this against the ticket or spec itself.)
- Does every changed line trace back to the task? (Reformatting, renames or refactors of code the task didn't need are scope creep — ask for them to be split out.)
- Are edge cases handled (null, empty, boundary values)?
- Are error paths handled (not just the happy path)?
- Does it pass all tests? Are the tests actually testing the right things?
- Are there off-by-one errors, race conditions, or state inconsistencies?
- Does it change a contract — an endpoint path or method, a request or response field, an error code, an enum's meaning, a table or column? Then its spec or reference doc is updated in the same change, or the PR says what is now stale and who updates it. Neither → Required. The reviewer names the doc; it does not edit it.
- Does a migration say whether it can be rolled back? An irreversible one is a one-way door and the PR's Merge Danger says so.

### 2. Readability & Simplicity

Can another engineer (or agent) understand this code without the author explaining it?

- Are names descriptive and consistent with project conventions? (No `temp`, `data`, `result` without context)
- Is the control flow straightforward (avoid nested ternaries, deep callbacks)?
- Is the code organized logically (related code grouped, clear module boundaries)?
- Are there any "clever" tricks that should be simplified?
- **Could this be done in fewer lines?** (1000 lines where 100 suffice is a failure)
- **Are abstractions earning their complexity?** (Don't generalize until the third use case)
- Would comments help clarify non-obvious intent? (But don't comment obvious code.)
- Are there dead code artifacts: no-op variables (`_unused`), backwards-compat shims, or `// removed` comments?
- Does the diff show a smell from `${CLAUDE_PLUGIN_ROOT}/references/code-smell-baseline.md` (Mysterious Name, Duplicated Code, Feature Envy, Speculative Generality, …)? Report each as `Optional: possible <smell>` with the hunk — a judgement call, never a hard violation, and a documented project standard overrides it.
- **Is a new conditional bolted onto an unrelated flow?** That's a design smell, not a nit — push the logic into its own helper, state, or policy instead of tangling an existing path.
- **Do repeated conditionals on the same shape appear?** They signal a missing model or dispatcher. A "temporary" branch is usually permanent debt.

### 3. Architecture

Does the change fit the system's design?

- Does it follow existing patterns or introduce a new one? If new, is it justified?
- Does it maintain clean module boundaries?
- Is there code duplication that should be shared?
- Are dependencies flowing in the right direction (no circular dependencies)?
- Is the abstraction level appropriate (not over-engineered, not too coupled)?
- **Does this refactor reduce complexity or just relocate it?** Count the concepts a reader must hold to follow the change. If a "cleaner" version leaves that count unchanged, it isn't cleaner — prefer the restructuring that makes whole branches, modes, or layers disappear over one that re-centralizes the same logic. Prefer deleting an abstraction to polishing it.
- **Is feature-specific logic leaking into a shared or general-purpose module?** Keep logic in its owning layer, reuse the existing canonical helper instead of a near-duplicate, and don't normalize architectural drift.
- **Are type boundaries explicit?** Question gratuitous `any`/`unknown`/optional/casts and silent fallbacks that paper over an unclear invariant — making the boundary explicit often makes the surrounding control flow simpler.

### 4. Security

For detailed security guidance, see `security-and-hardening`. Does the change introduce vulnerabilities?

- Is user input validated and sanitized?
- Are secrets kept out of code, logs, and version control?
- Is authentication/authorization checked where needed?
- Are SQL queries parameterized (no string concatenation)?
- Are outputs encoded to prevent XSS?
- Are dependencies from trusted sources with no known vulnerabilities?
- Is data from external sources (APIs, logs, user content, config files) treated as untrusted?
- Are external data flows validated at system boundaries before use in logic or rendering?

### 5. Performance

For detailed profiling and optimization, see `performance-optimization`. Does the change introduce performance problems?

- Any N+1 query patterns?
- Any unbounded loops or unconstrained data fetching?
- Any synchronous operations that should be async?
- Any unnecessary re-renders in UI components?
- Any missing pagination on list endpoints?
- Any large objects created in hot paths?

## The Spec Axis

The five axes ask whether the code is good; the Spec axis asks whether it is the code that was asked for. Run it as its own pass so neither hides the other: code can follow every standard and still build the wrong thing, or do exactly what the ticket asked and still break the conventions.

1. **Find the spec**, in this order: ticket refs in the commit messages or branch name (read them with the `nxv:issue-tracker` skill); a ticket or path the user passed; a spec under `spec.path` of the project config (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`) matching the branch or feature. None found → ask once; "there is none" → report `Spec: no spec available` and skip this axis. Running as a subagent (e.g. a persona in `/nxv:ship`) you cannot ask: report `Spec: no spec found` and skip.
2. **Spawn one fresh-context subagent** (`general-purpose`) as you start the five-axis pass, so both run at once. Without an Agent tool (a subagent cannot spawn another), do the Spec pass yourself after the five axes, reading only the spec and the diff, and keep its findings separate. Give it only: the diff command of the change under review (for a branch, `git diff --merge-base <base>` plus `git ls-files --others --exclude-standard`), the commit list, and the spec path or fetched ticket text — nothing from your own review. Brief: "Report (a) requirements the spec asks for that are missing or partial; (b) behavior in the diff nobody asked for (scope creep); (c) requirements that look implemented but wrongly. Quote the spec line for each finding. Under 400 words." A diff under ~20 lines: check it yourself instead of spawning.
3. **Report it under its own `## Spec` heading**, next to the five-axis findings, not merged into them. Label each Spec finding with the same severity prefixes (a missing or wrong requirement is at least Required) so callers such as `/nxv:test` can act on it.

## Structural Remedies

When you flag a structural problem, propose the move — not just the problem. A review that only says "this is complex" leaves the author guessing. Reach for a named restructuring:

- **Replace a chain of conditionals** with a typed model or an explicit dispatcher.
- **Collapse duplicate branches** into a single clearer flow.
- **Separate orchestration from business logic** so each reads on its own.
- **Move feature-specific logic** out of a shared module into the package that owns the concept.
- **Reuse the canonical helper** instead of a bespoke near-duplicate.
- **Make a type boundary explicit** so downstream branching disappears.
- **Delete a pass-through wrapper** that adds indirection without clarifying the API.
- **Extract a helper, or split a large file** into focused modules.

Prefer the remedy that removes moving pieces over one that spreads the same complexity around.

## Change Size and Description

A diff over ~300 changed lines, a change that mixes refactoring with new behavior, or a PR
description to judge → read `references/change-sizing-and-descriptions.md` (size targets,
splitting strategies, what a description must say).

## Review Process

### Step 1: Understand the Context

Before looking at code, understand the intent:

```
- What is this change trying to accomplish?
- What spec or task does it implement? (Found → start the Spec axis subagent now.)
- What is the expected behavior change?
```

### Step 2: Review the Tests First

Tests reveal intent and coverage:

```
- Do tests exist for the change?
- Do they test behavior (not implementation details)?
- Are edge cases covered?
- Do tests have descriptive names?
- Would the tests catch a regression if the code changed?
```

Answer the last question by experiment, not by reading. Invert one condition the change adds (drop a negation, swap `&&` for `||`), run the suite, then restore the file from a copy. A mutation that stays green is a finding: name the test case that is missing.

Then check that the change did not lower the bar to get green. Run the floor guard from the repository root:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/code-review-and-quality/scripts/floor-guard.py [--base <branch>]
```

It reads the diff from the merge base with `--base` (default: the remote's default branch) to the working tree, untracked files included, and reports file and line for five moves: a new suppression (`@ts-ignore`, `eslint-disable`, `rubocop:disable`, `phpcs:ignore`, `# noqa`, `istanbul ignore`, …), an added skip or focus (`.skip`, `.only`, `xit`, `markTestSkipped`, `@pytest.mark.skip`, …), a deleted test file, an assertion removed from a test file that stayed, and unfinished work (a `TODO`, an empty `catch`, a "not implemented" stub). Exit `0` clean, `1` findings, `2` it could not run (not a git repo, no merge base); never read a `2` as clean. Each finding is Required unless the change explains it (a test removed together with the feature it tested, a suppression with a linked reason); report the explained ones as `FYI`. It is a regex check for the cheap roads to green, not proof of their absence.

### Step 3: Review the Implementation

Walk through the code with the five axes in mind:

```
For each file changed:
1. Correctness: Does this code do what the test says it should?
2. Readability: Can I understand this without help?
3. Architecture: Does this fit the system?
4. Security: Any vulnerabilities?
5. Performance: Any bottlenecks?
```

Then two passes that a file-by-file read skips:

- **Deleted lines.** Read the removed (`-`) lines on their own: a guard, a cleanup, a side effect or an error branch that went away with no replacement.
- **Callers.** For every changed signature, return type, thrown error or exported name, search every caller and check each one was updated. An incomplete search and an empty result look the same, so name the search you ran (`rg -n 'formatPrice\('`).

### Step 4: Categorize Findings

Give every candidate one verdict before reporting it:

- **Confirmed** — the trigger and the wrong effect are both traced in the code. Report it at its severity.
- **Plausible** — a mechanism and a trigger are named, but one half is not traced. Report it as Required at most, with the one check that would settle it.
- **Refuted** — a line, a type, a guard, a caller or a test rules it out. Drop it.

Refute only on something the code shows, never because the trigger seems unlikely: a race, a null on an error path, a cold cache, a falsy zero and a retry are all reachable states. A candidate that names neither a mechanism nor a trigger is dropped as well. Label defects that already exist in the base separately from regressions this change introduces. Zero findings is a valid result; do not invent one.

Number the findings by severity (`C1`, `R1`, `O1`, `N1`) so a re-review can say which ones closed.

Label every comment with its severity so the author knows what's required vs optional:

| Prefix | Meaning | Author Action |
|--------|---------|---------------|
| *(no prefix)* | Required change | Must address before merge |
| **Critical:** | Blocks merge | Security vulnerability, data loss, broken functionality |
| **Nit:** | Minor, optional | Author may ignore — formatting, style preferences |
| **Optional:** / **Consider:** | Suggestion | Worth considering but not required |
| **FYI** | Informational only | No action needed — context for future reference |

This prevents authors from treating all feedback as mandatory and wasting time on optional suggestions.

**Lead with what matters.** Order findings by leverage: correctness and security first, then structural regressions and missed simplifications, then everything else. Don't bury a real issue under cosmetic nits — a few high-conviction comments beat a long list. If you have one structural problem and ten nits, the structural problem *is* the review.

### Step 5: Verify the Verification

Check the author's verification story:

```
- What tests were run?
- Did the build pass?
- Was the change tested manually?
- Are there screenshots for UI changes?
- Is there a before/after comparison?
```

Reviewing a PR or a commit (not your own uncommitted work), before you run tests or probes yourself, confirm the checkout is clean and on the reviewed ref (`git status --short` is empty and `git rev-parse HEAD` matches the PR head), and name that ref in the review. A working copy can hold uncommitted edits from another session, so evidence from it may describe code that is not in the change.

Say what the verification does not cover: a passing unit suite says nothing about the migration, the real API or the browser. Write it as "Not verified: <what>", never as "tests pass".

### Re-review After a Fix

Code written to answer a review is the least-checked code in the change. A PR you reviewed on GitHub that got new commits → `scripts/review-mode.py <PR>`, then `references/re-review.md`. After Critical / Required findings are fixed in this session:

1. Re-run the narrowest check that covers the fix.
2. Re-review only the files the fix touched and their callers, keeping the finding IDs: `R1 closed, R2 still open, R3 new`.
3. At most two rounds. Still Critical or Required after round two → stop and hand it to the user: what remains (`file:line`), what each round tried, whether it looks like a design problem rather than a code one, and the options.

Never lower a severity to get out of the loop, and do not fix Nits inside it.

## Team Practice

Setting up a second-model review, review turnaround, or settling a disagreement with the author
→ read `references/team-review-practice.md`.

## Dead Code Hygiene

After any refactoring or implementation change, check for orphaned code. Split it by who made it dead:

- **Orphaned by this change** — imports, variables, functions or files that *this change* left unused: remove them in the same change, no need to ask.
- **Already dead before this change** — list it and **ask before deleting:** "Should I remove these now-unused elements: [list]?" Removing it is a separate change.

Don't leave dead code lying around — it confuses future readers and agents. But don't silently delete things you're not sure about. When in doubt, ask.

```
DEAD CODE IDENTIFIED:
- formatLegacyDate() in src/utils/date.ts — replaced by formatDate()
- OldTaskCard component in src/components/ — replaced by TaskCard
- LEGACY_API_URL constant in src/config.ts — no remaining references
→ Safe to remove these?
```

## Honesty in Review

When reviewing code — whether written by you, another agent, or a human:

- **Don't rubber-stamp.** "LGTM" without evidence of review helps no one.
- **Don't soften real issues.** "This might be a minor concern" when it's a bug that will hit production is dishonest.
- **Quantify problems when possible.** "This N+1 query will add ~50ms per item in the list" is better than "this could be slow."
- **Push back on approaches with clear problems.** Sycophancy is a failure mode in reviews. If the implementation has issues, say so directly and propose alternatives.
- **Accept override gracefully.** If the author has full context and disagrees, defer to their judgment. Comment on code, not people — reframe personal critiques to focus on the code itself.

## Dependency Changes

The diff adds, removes or upgrades a dependency (a manifest or lockfile changed) → read
`references/dependency-review.md` and review the bump as a code change: changelog read, one
package per change, lockfile diff reviewed, suite green before and after.

## The Review Checklist

A checklist-form review, or a last self-check before giving the verdict → `references/review-checklist.md`.

## See Also

- For detailed security review guidance, see `${CLAUDE_PLUGIN_ROOT}/references/security-checklist.md`
- For performance review checks, see `${CLAUDE_PLUGIN_ROOT}/references/performance-checklist.md`
- For the code smells every review matches against, see `${CLAUDE_PLUGIN_ROOT}/references/code-smell-baseline.md`

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "It works, that's good enough" | Working code that's unreadable, insecure, or architecturally wrong creates debt that compounds. |
| "I wrote it, so I know it's correct" | Authors are blind to their own assumptions. Every change benefits from another set of eyes. |
| "We'll clean it up later" | Later never comes. The review is the quality gate — use it. Require cleanup before merge, not after. |
| "AI-generated code is probably fine" | AI code needs more scrutiny, not less. It's confident and plausible, even when wrong. |
| "The tests pass, so it's good" | Tests are necessary but not sufficient. They don't catch architecture problems, security issues, or readability concerns. |
| "The refactor makes it cleaner" | Relocating complexity isn't reducing it. If the reader still holds the same number of concepts, the structure didn't improve — look for the version where branches disappear. |
| "It's only a small addition to this file" | Small diffs still push files past a healthy size and bolt branches onto unrelated flows. Judge the resulting structure, not the diff size. |
| "It's just a version bump" | A bump is a behavior change you didn't write. Read the changelog; semver doesn't guarantee no breakage. |
| "I'll upgrade everything in one PR to save time" | A bulk bump that breaks the build hides which package did it. One dependency per change keeps the cause and the revert clean. |

## Red Flags

- PRs merged without any review
- Review that only checks if tests pass (ignoring other axes)
- "LGTM" without evidence of actual review
- Security-sensitive changes without security-focused review
- Large PRs that are "too big to review properly" (split them)
- No regression tests with bug fix PRs
- Review comments without severity labels — makes it unclear what's required vs optional
- Accepting "I'll fix it later" — it never happens
- A refactor that moves code around without reducing the number of concepts a reader must hold
- A change that grows an already-large file instead of decomposing it
- New conditionals scattered into unrelated code paths (a missing abstraction)
- A bespoke helper that duplicates an existing canonical one, or feature logic placed in a shared module
- A bulk "bump dependencies" PR with no changelog review and no per-package isolation
- A lockfile change that's hand-edited, uncommitted, or merged without reviewing its diff

## Verification

After review is complete:

- [ ] All Critical issues are resolved
- [ ] All Required (no-prefix) changes are resolved or explicitly deferred with justification
- [ ] Tests pass
- [ ] Build succeeds
- [ ] The verification story is documented (what changed, how it was verified)
- [ ] Dependency upgrades were reviewed against their changelog, isolated per package, and verified by a green suite with the lockfile diff reviewed

**Presumptive blockers:** surface and propose the simpler design for each of these; escalate to Required only when the change actively makes structure worse: a refactor that relocates complexity instead of reducing it; a change that pushes a file past the size boundary with no decomposition; feature logic added to a shared module; a near-duplicate of an existing canonical helper; a silent fallback that hides an unclear invariant.
