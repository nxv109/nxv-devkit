---
description: Generate a team-readable AIDD flow document (default docs/aidd-flow.md) from this kit's commands and the project's config - main flow, bug flow, change-request flow, who signs off where. Never overwrites an existing file without --force.
argument-hint: "[--output PATH] [--force]"
disable-model-invocation: true
model: sonnet
effort: low
---

Write one document that tells a team how AI-driven development (AIDD) runs in this project with
this kit, so a Dev, QA or BA / PM can read it once and know which command to type, who decides,
and where the files land. "AIDD flow" here means exactly the steps this kit has: no stage the kit
does not run is added, and none is renamed.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `glossary`, `requirements.path`,
`spec.path`, `spec.owner_role`, `plan.path`, `base_branch`, `trackers.default`, `layers`, `pr.*`
refer to it.

`$ARGUMENTS`, all optional:
- `--output PATH` — write there instead of `docs/aidd-flow.md` (relative to the git toplevel).
- `--force` — allow replacing a file already at that path. Pass it only when the user did.

## 1. Check the target first

Before reading anything else: if the target exists and `--force` was not passed → STOP. Show the
path and its modified time, and ask: replace it (`--force`) or another `--output`. Never add
`--force` on your own — the team may have edited the file.

## 2. Read the facts

Every statement in the document must come from something you read in this run. Do not write
from memory of the kit.
- The commands in scope, in full, from `${CLAUDE_PLUGIN_ROOT}/commands/`: `discover`, `spec`,
  `plan`, `build`, `auto`, `test`, `review`, `ship`, `bug-analyze`, `bug-report`, `cr`. For each
  take: what it needs as input, the file it writes, where it stops for the user, who it hands over
  to next. `auto` is the unattended mode of the main chain: say what it decides alone, where its
  decisions are logged and which actions it holds for a person.
- The kit version: `${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json`.
- The project settings listed under **Config**. A key that is not set shows its default from the
  schema, marked as default.

Release, e2e and the helper commands (`code-simplify`, `webperf`, `handoff`, `retro`) are out of
scope: one line points to the kit's README for them.

## 3. Write the document

In `language` (terms per `glossary` when set). Written for a reader who was not in the session, per
`${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`. Aim for about two printed pages: tables and
short lines, no paragraph longer than three sentences. Sections, in this order:

1. **In short** — 3–6 sentences: what the flow is, that the AI does the work between steps and a
   person decides at each stop, where the files land.
2. **The flow at a glance** — a Mermaid flowchart (top to bottom, quoted labels), then the table
   `Step | Command | Needs | Produces | Who signs off`. The table carries every fact; the diagram
   repeats it. Main chain plus two side entries — a QA bug and a customer change request — that join
   the chain where the commands say they do (`cr` splits into small and large; the bug flow ends
   in `bug-report`).
3. **Which command, when** — `Situation | Type | Why not another`. Include the cases people mix
   up: a bug (the spec already asks for the behavior and the code does not do it) versus a change
   request (the spec itself must change).
4. **By role** — Dev, QA, BA / PM: three to five lines each on what they do and what they decide.
   A deviation from the spec is signed off by `spec.owner_role`. A role gets only duties the
   commands give it.
5. **Where the AI stops, and what it never does alone** — the stops and sign-offs read in step 2;
   no code in `bug-analyze` or `cr`, no spec change before a yes, no PR before asking, no "tested
   OK" for a check that did not run.
6. **One round, start to finish** — a short example, labelled as an illustration, using
   invented neutral values (never data from this project). Bug flow is the default pick.
7. **This project's settings** — a table `Setting | Value` from the config: language, where the
   brief, spec and plan are saved, base branch, tracker, PR skill. For each `layers[]` entry
   that sets `plan_with`, `implement_with`, `gates` or `review_with`: name it and say which
   commands do not apply to it and what replaces them. No URLs, tokens or account names.

Last line of the document: `Based on nxv-devkit <version>, <date>. After updating the kit,
regenerate with /nxv:aidd-doc --force (this replaces edits made by hand).` No "Generated with…" line,
no AI attribution.

Before saving, check: every `/nxv:<name>` written exists as a file in `${CLAUDE_PLUGIN_ROOT}/commands/`;
every table row traces to a line read in step 2; a term used before its definition gets a gloss.

## 4. Save and report

`mkdir -p` the target's folder, write the file (new file, or `--force`), do not commit it.
Report the path, the line count, and anything you could not find in the kit or config and so left
out. Remind the user it is uncommitted and that `--force` replaces a hand-edited copy.
