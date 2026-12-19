---
description: Turn a vague customer requirement into an agreed requirement brief before any spec
argument-hint: "<the requirement: pasted text, file paths or links> | update"
disable-model-invocation: true
model: opus
---

Invoke the `nxv:requirement-discovery` skill.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `glossary` and `requirements.path` refer to it.

`$ARGUMENTS` is the requirement: text pasted in, paths to an RFP, emails or meeting notes, or
links. Read all of it first. Empty → ask the user what the customer asked for; do not invent a
project.

Run the skill's update mode when `$ARGUMENTS` is `update` or carries answers to an existing
brief's Open Q&A rows (glob `requirements.path` with `*` for `{slug}`; several matches → ask
which): take in the customer's answers instead of starting over. A brief for another project or
an earlier phase does not trigger update mode: Step 0 sizes the new input, proposes its own slug
and names the existing brief as context.

Follow the skill's steps in order: size the request, hypothesize and name the domain, the why in
open questions one at a time, then grilling rounds per
`${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md` for the rest, forks through the
`nxv:brainstorm` skill, the brief, the builder and domain checks.

Write the brief in `language` (terms per `glossary` when set): a draft for the checks, then
the final file at `requirements.path` only after the user's explicit yes. Finish with the open
Q&A count and the next step: one `/nxv:spec` per Must function, with the brief as input.
