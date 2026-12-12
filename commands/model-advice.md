---
description: Check the model and effort of commands, skills and agents against the kit's rules and propose fixes. Edits frontmatter only after an explicit yes; never commits.
argument-hint: "[file or folder …] (default: commands/, agents/, skills/ and their .claude/ copies)"
disable-model-invocation: true
model: sonnet
---

Read `${CLAUDE_PLUGIN_ROOT}/references/model-and-effort.md` and
`${CLAUDE_PLUGIN_ROOT}/references/model-escalation.md` first; every proposal cites a row of them.

## 1. Collect the files

`$ARGUMENTS` names files or folders. None given → every one of these that exists in the current
repo: `commands/*.md`, `agents/*.md`, `skills/*/SKILL.md`, `.claude/commands/*.md`,
`.claude/agents/*.md`, `.claude/skills/*/SKILL.md`. Nothing found → say so and stop.

## 2. Classify each file

Read its frontmatter (`model`, `effort`, `disable-model-invocation`, `context`) and enough of the
body to answer:

- **Who runs it** — the user as `/name`, or Claude through the Skill tool (a skill without
  `disable-model-invocation: true` can be either).
- **Turns** — one turn, or a dialogue that stops for the user's answers or sign-off.
- **Difficulty** — fixed, or changing from call to call (implementation, debugging).
- **Cost of a miss** — caught by tests, or slips through (plan, review, audit).

Map it to one row of "By kind of work" and derive the proposed `model` and `effort`.

## 3. Report

Open with "In short" per `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`, then one table of the
files that need a change:

| File | Now | Proposed | Why | Flag |
|---|---|---|---|---|

- **Now / Proposed** — `model · effort`, with `—` for a field that is not set.
- **Why** — one line naming the row it maps to.
- **Flag**, when one applies:
  - `no effect` — `model:` on a skill that Claude invokes itself;
  - `needs escalation` — a cheaper model on work whose difficulty changes, with no path to opus;
  - `default effort` — `effort: medium` repeats the default and can go;
  - `unknown value` — a `model` or `effort` value that is not a known alias, ID or level.

After the table, one line: how many files already match. A `needs escalation` flag gets a short
proposed paragraph for the body, modeled on the "Hard task" paragraph of `/nxv:build`.

## 4. Apply only after a yes

Stop and ask whether to apply the frontmatter changes. On an explicit yes, change only the `model:`
and `effort:` lines (add, update or remove them; `effort:` goes right under `model:`) and leave the
body alone — escalation paragraphs are applied only when the user asks for them by name. Then list
the files changed and the check to run per `model-and-effort.md` → "Checking". Never commit.
