---
name: planning-and-task-breakdown
description: Breaks work into ordered tasks. Use when you have a spec or clear requirements and need to break work into implementable tasks. Use when a task feels too large to start, when you need to estimate scope, or when parallel work is possible.
---

# Planning and Task Breakdown

> **Layers with their own flow:** if the project config (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`) lists the work under a `layers[]` entry that sets `plan_with`, do not use this skill for it — plan with those skills. "Phase" in this skill is unrelated to that layer's own plan phases.

## Overview

Decompose work into small, verifiable tasks with explicit acceptance criteria. Good task breakdown is the difference between an agent that completes work reliably and one that produces a tangled mess. Every task should be small enough to implement, test, and verify in a single focused session.

## When to Use

- You have a spec and need to break it into implementable units
- A task feels too large or vague to start
- Work needs to be parallelized across multiple agents or sessions
- You need to communicate scope to a human
- The implementation order isn't obvious

**When NOT to use:** Single-file changes with obvious scope, or when the spec already contains well-defined tasks.

## The Planning Process

### Step 1: Enter Plan Mode

Before writing any code, operate in read-only mode:

- Read the spec and relevant codebase sections
- Identify existing patterns and conventions
- Map dependencies between components
- Note risks and unknowns

**Do NOT write code during planning.** The output is a plan document, not implementation.

### Step 2: Identify the Dependency Graph

Map what depends on what, foundations first (schema → models → endpoints → client → UI).

Write the result as a **table with waves**, not an ASCII graph: one row per task, its `Blocked by`
list, its wave, and a one-line critical path. How to build it, plus the optional Mermaid form:
`references/dependency-view.md`.

Implementation order follows the dependency graph bottom-up: build foundations first.

### Step 3: Slice Vertically

Instead of building all the database, then all the API, then all the UI — build one complete feature path at a time:

**Bad (horizontal slicing):**
```
Task 1: Build entire database schema
Task 2: Build all API endpoints
Task 3: Build all UI components
Task 4: Connect everything
```

**Good (vertical slicing):**
```
Task 1: User can create an account (schema + API + UI for registration)
Task 2: User can log in (auth schema + API + UI for login)
Task 3: User can create a task (task schema + API + UI for creation)
Task 4: User can view task list (query + API + UI for list view)
```

Each vertical slice delivers working, testable functionality.

**Prefactor first.** If a small refactor makes the slices easier ("make the change easy, then make the easy change"), make it the first task.

**Wide refactors are the exception.** One mechanical change whose blast radius breaks every call
site at once (rename a column, retype a shared symbol) cannot land as a green vertical slice:
sequence it expand → migrate in batches → contract, as `references/wide-refactor-sequencing.md` shows.

### Step 4: Write Tasks

Each task follows this structure:

```markdown
## Task [N]: [Short descriptive title]

**Description:** One paragraph explaining what this task accomplishes.

**Acceptance criteria:**
- [ ] [Specific, testable condition]
- [ ] [Specific, testable condition]

**Verification:**
- [ ] Tests pass: `pnpm test -- -t "feature-name"`
- [ ] Build succeeds: `pnpm build`
- [ ] Manual check: [description of what to verify]

**Blocked by:** [Task numbers that must be done before this one can start, or "None — can start now"]

**Files likely touched:**
- `src/path/to/file.ts`
- `tests/path/to/test.ts`

**Estimated scope:** [Small: 1-2 files | Medium: 3-5 files | Large: 5+ files]
```

### Step 5: Order and Checkpoint

Arrange tasks so that:

1. Dependencies are satisfied (build foundation first)
2. Each task leaves the system in a working state
3. Verification checkpoints occur after every 2-3 tasks
4. High-risk tasks are early (fail fast)

List only the blockers that genuinely gate a task — an edge "just to be safe" serializes work that could run in parallel. The **frontier** is every task whose blockers are all done: that is what can start next, and frontier tasks that touch no common files can run in parallel. A purely linear chain is worked top to bottom.

Add explicit checkpoints:

```markdown
## Checkpoint: After Tasks 1-3
- [ ] All tests pass
- [ ] Application builds without errors
- [ ] Core user flow works end-to-end
- [ ] Review with human before proceeding
```

### Step 6: Read the Plan Back Against the Repo

A plan written from memory carries invented commands, moved files and mismatched names into `/nxv:build auto`. Before saving or presenting it, reopen what it claims:

- Every path under "Files likely touched" exists, or is marked as new.
- Every library, env var, column or helper a task relies on is really there (search the manifest, schema or source).
- Every verification command exists (package scripts, Makefile, CI).
- A changed signature, endpoint or config key: count its consumers by search and write the count and the command in the task. Zero for an existing export is "inconclusive", not "no callers".
- A name one task defines and a later task uses is spelled the same in both.
- Every acceptance criterion of the spec maps to at least one task.

Fix what the repo settles. A question the repo can answer is not an open question; what it cannot settle goes under Open Questions with who answers it. Two passes at most.

## Task Sizing Guidelines

| Size | Files | Scope | Example |
|------|-------|-------|---------|
| **XS** | 1 | Single function or config change | Add a validation rule |
| **S** | 1-2 | One component or endpoint | Add a new API endpoint |
| **M** | 3-5 | One feature slice | User registration flow |
| **L** | 5-8 | Multi-component feature | Search with filtering and pagination |
| **XL** | 8+ | **Too large — break it down further** | — |

If a task is L or larger, it should be broken into smaller tasks. An agent performs best on S and M tasks.

**When to break a task down further:**
- It would take more than one focused session (roughly 2+ hours of agent work)
- You cannot describe the acceptance criteria in 3 or fewer bullet points
- It touches two or more independent subsystems (e.g., auth and billing)
- You find yourself writing "and" in the task title (a sign it is two tasks)

## Output File

Save the plan to `plan.path` from the project config (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`; default `docs/plans/{slug}/plan.md`).

**Never overwrite an incomplete plan.** Before writing, check whether the target file already exists and still contains unchecked tasks (`- [ ]`):

- Same work being replanned (the user asked to revise or extend this plan) → update the existing file in place.
- Different work → **stop and ask.** The unchecked tasks may be mid-build in another session. Do not delete, overwrite, or rename the existing file on your own; present the conflict and let the user decide (finish the old plan first, explicitly discard it, or tell you where the new plan should go).

## Plan Document Template

```markdown
# Implementation Plan: [Feature/Project Name]

## Overview
[One paragraph summary of what we're building]

## Architecture Decisions
- [Key decision 1 and rationale]
- [Key decision 2 and rationale]

## Dependencies
[Table: Wave | Task | Blocked by | Parallel with, then "Critical path: ..." — see references/dependency-view.md]

## Task List

### Phase 1: Foundation
- [ ] Task 1: ...
- [ ] Task 2: ...

### Checkpoint: Foundation
- [ ] Tests pass, builds clean

### Phase 2: Core Features
- [ ] Task 3: ...
- [ ] Task 4: ...

### Checkpoint: Core Features
- [ ] End-to-end flow works

### Phase 3: Polish
- [ ] Task 5: ...
- [ ] Task 6: ...

### Checkpoint: Complete
- [ ] All acceptance criteria met
- [ ] Ready for review

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| [Risk] | [High/Med/Low] | [Strategy] |

## Open Questions
- [Question needing human input]
```

## Parallelization Opportunities

When multiple agents or sessions are available:

- **Safe to parallelize:** Independent feature slices, tests for already-implemented features, documentation
- **Must be sequential:** Database migrations, shared state changes, dependency chains
- **Needs coordination:** Features that share an API contract (define the contract first, then parallelize)

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "I'll figure it out as I go" | That's how you end up with a tangled mess and rework. 10 minutes of planning saves hours. |
| "The tasks are obvious" | Write them down anyway. Explicit tasks surface hidden dependencies and forgotten edge cases. |
| "Planning is overhead" | Planning is the task. Implementation without a plan is just typing. |
| "I can hold it all in my head" | Context windows are finite. Written plans survive session boundaries and compaction. |

## Red Flags

- Starting implementation without a written task list
- Tasks that say "implement the feature" without acceptance criteria
- No verification steps in the plan
- All tasks are XL-sized
- No checkpoints between tasks
- Dependency order isn't considered

## Verification

Before starting implementation, confirm:

- [ ] Every task has acceptance criteria
- [ ] Every task has a verification step
- [ ] Every task lists its "Blocked by" tasks (or "None"), and only edges that genuinely gate it
- [ ] The plan has a Dependencies table (waves + critical path), not an ASCII graph
- [ ] A wide refactor is sequenced expand → migrate → contract, not forced into one slice
- [ ] No pre-existing incomplete plan was overwritten without explicit user confirmation
- [ ] No task touches more than ~5 files
- [ ] Checkpoints exist between major phases
- [ ] The plan was read back against the repo (Step 6): paths, commands, consumer counts and names checked
- [ ] The human has reviewed and approved the plan
