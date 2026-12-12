---
description: Break work into small verifiable tasks with acceptance criteria and dependency ordering
disable-model-invocation: true
model: opus
effort: xhigh
---

Invoke the `nxv:planning-and-task-breakdown` skill.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `spec.path`, `plan.path`, `layers` refer to it.

Read the existing spec (at `spec.path`) and the relevant codebase sections. Then:

1. Enter plan mode — read only, no code changes
2. Identify the dependency graph between components and write it as a table with waves (the skill's `dependency-view.md`), not an ASCII graph
3. Slice work vertically (one complete path per task, not horizontal layers)
4. Write tasks with acceptance criteria and verification steps
5. Add checkpoints between phases
6. Present the plan for human review

Save the plan to `plan.path`.

If the target plan file already exists with unchecked tasks for different work, stop and ask before writing — never silently overwrite an incomplete plan.

**Layers with their own flow:** work inside a `layers[]` entry that sets `plan_with` does not use this command — plan it with those skills.
