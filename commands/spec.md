---
description: Start spec-driven development — write a structured specification before writing code
disable-model-invocation: true
model: opus
---

Invoke the `nxv:spec-driven-development` skill.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `spec.path` and `requirements.path` refer to it.

If a requirement brief exists at `requirements.path` (from `/nxv:discover`; glob it with `*` for
`{slug}`, several matches → ask which project this feature belongs to), read it first: its
Confirmed items are settled and are not asked again, its Assumed items are confirmed in the first
round, and its Open Q&A rows that touch this feature become the spec's Open Questions. Its Goals
and Function List are the yardstick: the spec's Objective names the goal and function this
feature serves.

Begin by understanding what the user wants to build. Clarify in grilling rounds per
`${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md` — numbered questions, each with your
recommended answer, facts looked up rather than asked — until no open decision remains. The
first round starts from:
1. The value check (`${CLAUDE_PLUGIN_ROOT}/skills/spec-driven-development/references/value-check.md`):
   the user's problem behind the request, who hits it and when, the outcome and its signal; with
   a brief, the goal it serves. No user outcome found → say so and let the user decide first
2. Core features and acceptance criteria
3. Tech stack preferences and constraints
4. Known boundaries (what to always do, ask first about, and never do)
5. For a feature with screens, their design: Figma link, mockups or screenshots (the brief's
   Constraints → Design says who makes it); none yet → specify behavior, design goes to Open Questions

Then generate a structured spec covering all six core areas: objective, commands, project structure, code style, testing strategy, and boundaries.

Save the spec at `spec.path` and confirm with the user before proceeding.
