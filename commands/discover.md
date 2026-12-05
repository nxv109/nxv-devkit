---
description: Turn a vague customer requirement into an agreed requirement brief before any spec
argument-hint: "<the requirement: pasted text, file paths or links> | update"
disable-model-invocation: true
---

Invoke the `nxv:requirement-discovery` skill.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `glossary` and `requirements.path` refer to it.

`$ARGUMENTS` is the requirement: text pasted in, paths to an RFP, emails or meeting notes, or
links. Read all of it first. Empty → ask the user what the customer asked for; do not invent a
project.

If a brief already exists at `requirements.path` for this project (glob it with `*` for `{slug}`;
several matches → ask which), or `$ARGUMENTS` is `update`, run the skill's update mode: take in
the customer's answers instead of starting over.

Follow the skill's steps in order: size the request, hypothesize, the why in open questions one
at a time, then grilling rounds per `${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md` for the
rest, forks through the `nxv:brainstorm` skill, the brief, the builder check.

Write the brief in `language` (terms per `glossary` when set): a draft for the builder check, then
the final file at `requirements.path` only after the user's explicit yes. Finish with the open
Q&A count and the next step: one `/nxv:spec` per Must function, with the brief as input.
