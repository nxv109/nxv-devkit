# Grilling Rounds

How to question the user until a plan, spec or bug report is fully understood. Used by
`/nxv:spec`, the `spec-driven-development` skill, `/nxv:discover` (after its open why questions),
the `brainstorm` skill and `/nxv:bug-analyze`.

## The design tree

Treat the open points as a **design tree**: every decision branches into the decisions that hang
off it. The **frontier** is every decision whose prerequisites are already settled: the questions
you can ask *now* without guessing at answers you have not heard yet.

## A round

Ask the whole frontier in one message, numbered, each with your recommended answer. Word each
question so that "yes" accepts the recommendation:

```
**Q1. <title>**: <the question; list the options when there are any>
→ Recommended: <your answer, and the one-line reason>

**Q2. <title>**: …
→ Recommended: …
```

A question whose answer depends on another question still open in this round belongs to a later
round. When a round has at most 4 questions and each has 2–4 clear options, `AskUserQuestion` may
carry it instead, the recommended option listed first and marked "(Recommended)", worded per
`${CLAUDE_PLUGIN_ROOT}/references/replies-and-questions.md`.

Then wait. The answers settle decisions and push the frontier outward; recompute it and ask the
next round.

## Facts are yours, decisions are the user's

Never ask the user for something you can look up: file contents, config values, existing
behaviour, what the spec or ticket says. Look it up yourself, or send a read-only subagent with a
fresh context (the command's `agents.code_reader` when it names one). Wait for that lookup before
the next round: its answer can settle a question, drop one or reveal a new dependency, so work out
the frontier again once it reports, then ask. Every decision (scope, behaviour, trade-offs, what
"done" means) goes to the user.

## Done

The session is done when the frontier is empty: every branch visited, nothing left silently
assumed. Restate the shared understanding in a few lines and act on it only after the user
confirms it.
