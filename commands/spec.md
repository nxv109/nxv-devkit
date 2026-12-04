---
description: Start spec-driven development — write a structured specification before writing code
disable-model-invocation: true
---

Invoke the `nxv:spec-driven-development` skill.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `spec.path` refers to it.

Begin by understanding what the user wants to build. Clarify in grilling rounds per
`${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md` — numbered questions, each with your
recommended answer, facts looked up rather than asked — until no open decision remains. The
first round starts from:
1. The objective and target users
2. Core features and acceptance criteria
3. Tech stack preferences and constraints
4. Known boundaries (what to always do, ask first about, and never do)

Then generate a structured spec covering all six core areas: objective, commands, project structure, code style, testing strategy, and boundaries.

Save the spec at `spec.path` and confirm with the user before proceeding.
