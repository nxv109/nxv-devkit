---
description: Analyze a QA bug before fixing — understanding, scope, spec cross-check, fix proposal. Stop and wait for sign-off, do NOT write code.
argument-hint: "<pasted bug | ticket id | GitHub issue (URL · owner/repo#N · alias#N) | short description> [screen:<code>]"
model: opus
effort: high
---

Bug analysis — **NOT FIXING YET, analysis only**.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `glossary`, `spec.*`, `agents.*` refer to it.

`$ARGUMENTS` is the bug to analyze. It can be: the verbatim ticket / GitHub issue pasted in,
a ticket ref, or a one-line description. Identify the ticket ref and read the ticket with the
`nxv:issue-tracker` skill (`${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/SKILL.md`). If
`$ARGUMENTS` is empty → ask the user, do not make up a bug.

Required fields. If any field is missing, ASK — do not infer. Ask every missing field in one
round per `${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md`; a recommended answer only where
the ticket or spec supports one, and the field stays open until the user answers:

- **Ticket**: written in normalized form (`<label>#123` / `<owner>/<repo>#123`)
- **Screen / feature**: a code matching `spec.screen_id` when set, else the feature name →
  spec at `spec.path`
- **Steps to reproduce**
- **Observed** — what QA sees
- **Expected** — what QA expects
- **Environment**: device / OS, browser or WebView, breakpoint (desktop·tablet·phone)

---

## Action — follow this exact order, do NOT write or modify code at any step

1. **Understanding** — restate the bug in your own words. Any field empty or ambiguous
   → ask before going further.
2. **Scope** — which side does the bug belong to: which repo / `layers[]` entry (frontend,
   backend, native iOS·Android, SDK…) or the QA environment? Show evidence in the code, do not guess.
3. **Spec cross-check** — quote the exact relevant spec lines (with `file:line`).
   Answer directly: is QA's bug description CORRECT, or did QA misread the spec?
   Spec says nothing about this case → state "spec silent" explicitly.
   **Recorded intent** — before calling the current behavior wrong, look for a record that it is
   deliberate: a test whose name states the rule, the commit that wrote the line (`git log -S`,
   `git blame`), a comment naming a constraint, an ADR. Found → quote it with its source and make
   it a sign-off point (keep the decision, or change it with a CR); do not call it a bug on your own.
4. **Reproduce in code** — trace the real path through the source, point to the line causing
   the bug. Cannot pin one line → list 3–5 ranked hypotheses instead, each falsifiable: "If <X>
   is the cause, then <changing Y> makes the bug disappear / <changing Z> makes it worse." The
   user may re-rank them; `/nxv:test` confirms the top one with a red test before fixing. Do not
   present a guess as the cause. Add **Why now**: the commit that introduced it (`git log -S`,
   `git bisect`), or "broken since written, path never exercised before".
5. **Fix proposal** — the simplest one that is still correct. Include: which files change, regression
   risk, which screens share that code. If it CANNOT be fixed, give the
   reason.
6. **Cross-platform** — split into two separate items:
   - *Inferable from code*: which platforms are affected (Windows · macOS ·
     WebView · iOS · Android), and why.
   - *Needs the user to verify on a real device*: list concretely what to test, and where.

   NEVER write "tested OK on <platform>" unless it was actually run.
7. **Spec deviation** — if the fix must deviate from the spec or design: stop, state the
   deviation + reason clearly, write "CR owed" for the user to confirm with the `spec.owner_role`;
   once confirmed, `/nxv:cr` writes it into the spec.

## Constraints

- Read source files via the `agents.code_reader` agent, do not use `Read` directly.
- Reply in `language`; when `glossary` is set, follow it for technical / UI / domain terms.
- Write it for a reader who was not in the session, per
  `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`: open with "In short".
- End with a NUMBERED list of the points the user needs to sign off on, each with your
  recommended answer and worded so "yes" accepts it (format: `grilling-rounds.md`), then STOP.

## After sign-off

Once the user has signed off on every point (or no points remain to sign off), ask with
`AskUserQuestion`: "Run `/nxv:test` to fix it now?"

- **Run /nxv:test (Recommended)** → invoke the `nxv:test` skill via the `Skill` tool. `args` include:
  the normalized ticket ref, screen, environment (device / OS / browser), the agreed fix
  direction (files to change + test cases to write). `/nxv:test` uses this conclusion directly, without
  re-analyzing.
- **Not yet** → STOP, remind the user to type `/nxv:test` when ready.

NEVER invoke another bug-triage skill on your own (one that re-runs triage and investigation
and opens its own PR) — the analysis above is the triage. The PR comes from `/nxv:test`,
which asks before opening it, after the tests are green and verified.
