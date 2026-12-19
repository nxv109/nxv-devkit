---
name: requirement-discovery
description: Use when a customer requirement or project idea is still vague - no settled goal, users, scope or success criteria yet - and must become an agreed requirement brief before any feature spec. Use when an RFP, an email, meeting notes or a one-line ask arrives for a new project or a large new area, when the customer's answers to open questions come back and the brief needs updating, or when the user says "discover", "clarify the requirement", "requirement brief" or "what does the customer actually want".
---

# Requirement Discovery

## Overview

Turn a vague customer requirement into a **requirement brief**: one document that says why the
project exists, who it serves, what it must do, what it must not do, and what is still waiting on
the customer. The brief comes before any spec. `spec-driven-development` then takes one feature
of it at a time.

People ask for what they think they should ask for. The brief is where that gap closes, before a
spec, a plan or a line of code locks the wrong thing in.

## When to Use

- A new project or a large new area, and the requirement is a paragraph, an RFP, an email thread
  or meeting notes
- The goal, the users, the scope or "done" is missing or contradictory
- The customer answered open questions and the brief must take the answers in (update mode)

**When NOT to use:** one feature whose goal and users are already known (`spec-driven-development`),
a bug (`/nxv:bug-analyze`), a single technical choice between options (`brainstorm`).

## Ground Rules

- **Facts are yours, decisions are theirs.** Read every input the user points at, and the repo if
  there is one, before asking anything. Never ask what a document already answers; confirm it
  instead: "The RFP says X — still true?"
- **Two sources of truth, labelled.** What the user or the customer said is *Confirmed*. What you
  filled in is *Assumed* and carries its reason. Nothing assumed is written as fact.
- **Do not block on the customer.** A question only the customer can answer goes into the brief's
  Q&A table and the session moves on. The user (developer, business analyst) answers what they can.
- **One brief per project.** It lives at `requirements.path` from the project config
  (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`; default `docs/requirements/{slug}/brief.md`),
  written in `language`, terms per `glossary` when set. `{slug}` is the project name in
  kebab-case, proposed in Step 0 and confirmed by the user. To find an existing brief, glob
  `requirements.path` with `*` for `{slug}`; more than one match → list them and ask which.
  A brief for another project or an earlier phase is context for a new input, not its brief:
  Step 0 proposes a new slug and names the existing brief.
- The user can opt out at any point ("just write it up"): write the brief from what is known,
  every gap marked Assumed or Open.

## The Process

### Step 0: Size the request

Say in one line which it is; the user can override.

- **Already clear** (goal, users and scope known, one feature): stop and hand over to `/nxv:spec`.
- **Several independent projects** in one ask (three or more areas that could ship apart): name
  them, agree on an order, discover one at a time.
- **A project**: continue. Propose its slug (the project name in kebab-case) and confirm it.
  A `brief.draft.md` left by an interrupted session: ask whether to resume from it or discard it.

### Step 1: Read, then hypothesize

Read everything supplied. Then write your current read in one sentence with an honest confidence
and what is missing:

```
HYPOTHESIS: The customer wants store managers to see stock-outs before opening, and
"inventory dashboard" is the convention that came to mind.
CONFIDENCE: ~30% — missing: who acts on it, what "stock-out" means for them, what success is
DOMAIN: multi-store retail operations (from "store managers", "stock-outs"); correct me if not
```

Name the domain from the input's words even when the user did not: one primary domain, a second
only when the project truly spans two. The user confirms or corrects it; it picks the expert for
the domain check (Step 5) and fills the brief's Domain line. Input too thin to tell → ask what
field the customer works in as an open question in Step 2.

### Step 2: The why — open questions, one at a time

Until the goal is understood, ask **open questions with no options and no recommended answer**,
one per message, each built on the last answer. A menu at this stage steers the user towards your
assumptions. Cover, as territory and not as a script: the problem today, who feels it, why now,
what success looks like and the signal that would show it, and **anti-goals** (what would make
this a failure even if it works).

When the ask names a solution ("a dashboard", "an app"), ask what goes wrong today without it, and
for whom. When an answer is convention or buzzword ("scalable", "like other apps", "modern"), ask:
"If you did not have to justify it to anyone, what would you actually want?"

When the user is the customer and asks you to propose instead of answering: write one
hypothesis for that point, marked Assumed with its reason, and ask only "what is wrong in it?".
Do not re-ask the same open question. After two such hand-offs, move to Step 3 and list the
Assumed why items in Assumptions to Validate.

### Step 3: The what — grilling rounds

Once the why is clear, switch to `${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md`: the whole
frontier per round, numbered, each with your recommended answer. Walk the blocks in order; each
depends on the ones before it:

1. **Users and roles** — who uses it, how many, what each role may do
2. **Key flows** — the few end-to-end journeys that matter, walked as real moments
3. **Function list** — every function with its role, a MoSCoW priority and a one-line "done when"
4. **Constraints** — deadline, budget, platforms, existing systems and data, integrations, law,
   design (who makes it, brand guide or design system, Figma or mockups); no design yet is
   not a blocker: record who will make it and when, open items go to Q&A
5. **Non-functional requirements** — when the user has no numbers, propose a draft from the
   project's nature, marked Assumed (needs customer confirmation); read
   `references/nfr-catalog.md` for the categories and typical drafts
6. **Out of scope** — what is explicitly not built, each with its reason

**Play back after each block**: a short description of that part (about 200 words), what they
said as theirs, what you filled in as your proposal with its reason, ending with "what is wrong
or missing?". Collect domain terms as they come up; confirm them together at the end, never
start by asking for a glossary.

### Step 4: Forks

A decision with real trade-offs (web or app, build or buy, phase 1 cut, which integration)
goes through the `brainstorm` skill (`${CLAUDE_PLUGIN_ROOT}/skills/brainstorm/SKILL.md`). Its
decision record lands in the brief's Decisions section.

### Step 5: Draft the brief, then the builder check

Write a **draft** from `references/brief-template.md` next to the final path, as `brief.draft.md`
(the final name with `.draft` before `.md`). Customer questions follow
`references/customer-questions.md`: business language, what the customer would experience under
each option, what the question blocks. Then run `python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <draft>` and fix every
FAIL (`${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`): the customer reads this file.

Then, in one message, dispatch fresh subagents pointed at the draft: the builder check
(`references/builder-check-prompt.md`), a developer who must plan from the brief alone and lists
where they would have to guess; and the domain check (`references/domain-check-prompt.md`), one
analyst per primary domain on the Domain line, at most 2, who lists what the domain needs that
the brief misses or gets wrong. Sort each point into one pile:

| Pile | Action |
|---|---|
| Answered already by the conversation or the inputs | Put the answer in the brief |
| Minor: a sensible builder could settle it without changing what gets built | Settle it, mark it Assumed as your call |
| Theirs: only the user or the customer can answer, and it changes what gets built | Ask the user in one message; what they cannot answer goes to Q&A |

A Regulation point is never Minor: it goes to Q&A for the customer's legal or compliance
contact, since a simulated analyst can be wrong about the law. That is the only extra round of
questions the checks produce. Without a subagent tool, read the draft as each reviewer yourself.

### Step 6: Confirm and save

Restate the brief in a few lines: outcome, users, success, constraints, out of scope, open Q&A
count. The gate is an explicit yes. "Sounds good", "whatever you think" or silence is not one: ask
what they would change, or offer two concrete choices. Only after the yes, move the draft to the
final path; the draft does not remain.

A proposal the user accepted in a round is written as Confirmed. The final yes approves the
brief; it does not confirm the remaining Assumed items, which stay in Assumptions to Validate
with how to validate them.

### Step 7: Update mode

When the brief exists and the customer has answered:

1. Read the brief; list the Q&A rows that are `Open` and the answers the user brings.
2. Record each answer in its row (`Answered`), fold it into the section its `Section` cell names,
   flip the row to `Reflected`, and turn the Assumed items it settles into Confirmed.
3. An answer that changes a Must function, the scope or a decision: say so before writing it.
   An answer that raises a new question adds a new `Open` row.
4. Add one line to the revision log. Same confirm gate as Step 6.

## Handoff

Each Must function becomes a `/nxv:spec` run with the brief as its input: the spec takes the
confirmed parts as settled and carries the open Q&A rows that touch the feature as open
questions. Features blocked by an open row wait or start with that part stubbed, the user's call.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The RFP is detailed, I can write the brief from it" | RFPs state what someone thought to write. Read it first, then confirm the why with the user; the gaps are where projects fail. |
| "I'll offer options, it is faster" | Before the why is clear, options steer. Ask open questions first. |
| "The customer is not here, so I can't proceed" | Customer-only questions go to Q&A; everything else moves on. |
| "No NFR numbers given, leave the section empty" | An empty section reads as "no requirement". Propose a draft, marked Assumed. |
| "The user said 'ok', ship the brief" | A vague ok is not a yes to the brief. Restate concretely and ask again. |

## Red Flags

- A menu of options before the goal is understood
- Assumed content written as if the customer said it
- A Must function with no "done when"
- An empty Out of scope section
- A Q&A row with no `Section` or written in technical terms
- Writing a spec, a plan or code from discovery without the user's yes on the brief

## Verification

- [ ] The why (problem, users, success and its signal, anti-goals) is in the user's own terms
- [ ] Every Must function has a role, a priority and a "done when"
- [ ] Every Assumed item has its reason; every open point is a Q&A row with `Section` and `Blocks`
- [ ] Out of scope lists items with reasons
- [ ] The domain was named in Step 1 and confirmed or corrected by the user
- [ ] The builder and domain checks ran (or the self-read, without a subagent tool); piles handled
- [ ] The user gave an explicit yes before the brief was saved
