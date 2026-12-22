---
description: Analyze a change request (CR) against the current spec — before → after, impact on code, tests and data, size. Stop for sign-off, then update the spec and hand over to /nxv:test or /nxv:plan. Writes no code.
argument-hint: "<pasted CR | ticket id | GitHub issue (URL · owner/repo#N · alias#N) | file or link | short description> [screen:<code>]"
model: opus
effort: high
---

Change request analysis — **NO CODE in this command**. The spec changes only after the user's yes.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `glossary`, `requirements.*`, `spec.*`,
`plan.*`, `layers`, `agents.*` refer to it.

`$ARGUMENTS` is the CR: the customer's text pasted in, a ticket ref, a file or link (email, meeting
notes), or a one-line description. A ticket ref is read with the `nxv:issue-tracker` skill
(`${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/SKILL.md`). Empty → ask the user, do not make up a CR.

Required fields. Look up what the ticket, spec or brief already answers; ask the rest in one round
per `${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md`. A field stays open until the user answers:

- **Source**: ticket in normalized form (`<label>#123` / `<owner>/<repo>#123`), or where the request
  came from (email, meeting, date)
- **Requested by**: customer, `spec.owner_role`, internal
- **Screen / feature**: a code matching `spec.screen_id` when set, else the feature name → spec at
  `spec.path`
- **Change**: the behavior asked for, stated as something a user can see or check
- **Why**: the reason behind it; it decides the edge cases the request does not mention

---

## Action — follow this exact order, do NOT write or modify code at any step

1. **Understanding** — restate the CR in your own words. Any field empty or ambiguous → ask first.
2. **Is it a CR?** — find the spec (and the brief at `requirements.path` when there is one):
   - Spec already asks for the new behavior and the code does not do it → a bug, not a CR. Say so
     and STOP: suggest `/nxv:bug-analyze`.
   - No spec for this feature → STOP: suggest `/nxv:spec`, or `/nxv:discover update` when goal,
     users or scope are still unsettled.
   - Asks for something that conflicts with a Confirmed item of the brief → a sign-off point (the
     brief changes too, through `/nxv:discover update`).
3. **Before → After** — quote every spec line the CR changes (`file:line`) next to its new
   wording, in a table `Spec line | Now | After the CR`. Lines the CR leaves unsettled (edge cases,
   errors, empty states, permissions) become questions, not your guesses.
   **Recorded intent** — the current rule may be deliberate: a test whose name states it, the commit
   that wrote it (`git log -S`, `git blame`), a comment naming a constraint, an ADR. Found → quote it
   with its source; the user decides whether the CR overrides it.
4. **Impact** — read the code through the `agents.code_reader` agent, show evidence, do not guess:
   - **Code**: files and the `layers[]` entry (repo) each belongs to
   - **Tests that encode the old rule**: name them; they will be changed first and go red
   - **Shared code**: other screens / features using the same path, which QA must retest
   - **Data**: records created under the old rule — need a migration, a backfill, or keep as is?
   - **Contracts**: API, events, exports, other repos or apps that read this behavior
   - **Work in progress**: unchecked tasks in the plan at `plan.path` that touch the same area
5. **Approach** — how the new rule gets into the code. A rule that lives in shared code (a helper,
   a model, a contract) can be changed there, or special-cased at the one screen the CR names.
   List the real ways when there are two or more, each with what changes and what breaks (callers,
   signature, data, contract, other repos). Choose the most correct: the rule stays in one place,
   every screen and every check that enforces it (a server check, an export) agrees, no copy of the
   logic is left behind. A wider impact or a breaking change is the cost of that way, not a reason
   to pick the narrow one; list it and let the sign-off decide. A special case at one screen is
   chosen only when the CR asks for the rule to differ there, and then it is a sign-off point:
   the other screens keep the old rule on purpose. Tie on correctness → the smaller impact.
   One way only → one line saying so.
6. **Size** — of the approach chosen in step 5, one of:
   - **Small**: one behavior, a few files, no data migration, no contract change → `/nxv:test`
   - **Large**: anything else → `/nxv:plan`, then `/nxv:build`

   State the reason in one line. No hours or days: estimating effort is the user's call.

## Constraints

- Read source files via the `agents.code_reader` agent, do not use `Read` directly.
- Reply in `language`; when `glossary` is set, follow it for technical / UI / domain terms.
- Write for a reader who was not in the session, per
  `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`: open with "In short".
- The steps are how you work, not the headings of the reply. Write the reply in this order, and
  state each fact once, with its `file:line`:
  1. **In short**: 3 to 6 sentences: what is asked, what changes, the size, what is left to decide.
  2. **Before → after**: step 3's table with only the lines that change, then the recorded intent
     when step 3 found one. A field the user gave is not restated; show a field only when you
     filled it in or it was ambiguous.
  3. **Impact**: step 4's rows that have evidence, each with `file:line`. Rows with nothing found
     collapse into one line ("No impact on: data, contracts, work in progress"). A problem you
     noticed outside this CR is one line at most.
  4. **Approach**: step 5, one line, or a short table (way · what changes · what breaks) with the
     chosen way marked and one line on why each other lost.
  5. **Size**: step 6, one line.
  6. **Sign-off**: the numbered list.
- A sign-off point is a decision with at least two reasonable answers. What the spec, the code or
  an earlier point already settles is stated in a line where it belongs, not asked. The new spec
  wording is one point, the table above it. The approach is a point when step 5 lists two ways. The
  size is a point only when the other size is a reasonable call; otherwise it stays under Size. Do not add behavior the CR did not ask for (a new
  label, a new message) to the spec wording: a case the CR leaves open becomes a question, and only
  the answer becomes spec text.
- End with the NUMBERED list of sign-off points (the new spec wording, each open edge case, data
  handling), each with your recommended answer and worded so "yes" accepts it (format:
  `grilling-rounds.md`), then STOP.

## After sign-off

1. **Update the spec** at `spec.path`: change the quoted lines in place to the agreed wording, and
   add a row to a `## Change History` section at the end of the spec (create it when missing):
   `Date | Source | Change | Approved by`. Show the diff of the spec, write it only after the user's
   explicit yes. Do not commit it here: it goes into the same PR as the code.
2. Next step, by size:
   - **Small** → ask with `AskUserQuestion`: "Run `/nxv:test` to implement the CR now?"
     - **Run /nxv:test (Recommended)** → invoke the `nxv:test` skill via the `Skill` tool. `args`
       include: the source ref, screen, the agreed behavior and approach, the tests that encode the old rule
       (change them first, they go red), the files to change. `/nxv:test` uses it as-is.
     - **Not yet** → STOP, remind the user to type `/nxv:test` when ready.
   - **Large** → STOP and give the user the line to type: `/nxv:plan` with the spec path and the
     CR's Change History row and the agreed approach, so the plan covers only this change. `/nxv:plan` is user-invoked
     only; do not call it yourself.

NEVER change the spec before the sign-off, and never start implementing from this command.
