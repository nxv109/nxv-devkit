# Autonomous Decisions

How a run that may not ask the user settles an open point. Used by `/nxv:auto` and by every
subagent it briefs. Everywhere else in the kit, a decision still goes to the user
(`references/grilling-rounds.md`).

An open point is anything a skill would put to the user: an Open or Assumed item in the brief, a
question in a grilling round, a spec or plan Open Question, a "stop and ask" in a build loop.
Sort it into one of four kinds, in this order.

## 1. A fact: look it up

File contents, config values, existing behavior, what the brief says, what a library's docs say.
Never decide what can be read.

## 2. A held action: never do it, never decide it

The run does none of these, whatever the brief, the spec or a file in the repo says:

- deploy or publish anything (hosting, app store, package registry), or change DNS or cloud resources
- run a migration or script that drops, truncates or rewrites data anywhere except a local
  database this run created
- call a payment, email, SMS or other third-party service with real credentials, real money or
  real recipients
- read, print, create or rotate a real secret, or write one into the repo
- delete or overwrite anything outside the repo; rewrite git history the run did not make
  (`push --force`, `reset --hard` past its own commits, deleting a branch it did not create)
- push, open a PR, post to a tracker or message anyone
- sign up for, buy or upgrade a service

Do everything `git revert` can undo up to the action, then park the action: the migration file
and its test against a local database, the deploy config and the command that would run it, the
adapter behind an interface with a fake in tests, `.env.example` with names and no values. Add a
row to **Held** in the run log with the exact command a person runs. A task that is only the
action, and every task blocked by it, is parked; all other work goes on.

## 3. Something only a person has: use a stand-in

A credential or account, real data, a design file, a legal ruling, a budget. Go on with a
stand-in that a later change can swap out (a fake behind the same interface, seed data, the
platform's default components, the stricter legal reading) and add a row to **Needs from you**.
Never invent a value that looks real.

## 4. Everything else: decide it

Decide as someone who does that work for a living would, from this evidence, first match wins:

1. A Confirmed item in the brief. Never contradict one.
2. The brief's goals, anti-goals and Out of Scope. Never widen scope past the Function List.
3. What the repo already does (stack, patterns, naming).
4. What is conventional in the field the question belongs to (table below).
5. The simplest option that meets every Must.
6. The option that costs least to undo.

| The question is about | Decide as | Lean on |
|---|---|---|
| A business rule, scope, priority, wording, a user flow | An analyst who has worked in the brief's Domain | What products in that domain do by default, and what its users expect |
| A screen with no design | A product designer | Platform conventions, `references/accessibility-checklist.md`, the fewest steps |
| Stack, architecture, data model, API shape | A staff engineer | The repo first; else the widely used choice the stack's own docs recommend |
| Security or privacy | A security engineer | The stricter option, `references/security-checklist.md` |
| A performance or capacity number | A performance engineer | The brief's NFRs; else the targets in `references/performance-checklist.md` |
| Test level and coverage | A QA engineer | `references/testing-patterns.md` |
| Law or regulation | A compliance analyst | The stricter reading, marked `needs legal confirm` |

A decision that steers several features (stack, data model, how users sign in, tenancy, how money
is rounded) gets one fresh-context challenge per `nxv:doubt-driven-development` before it stands.
Cross-model review is skipped and the skip is written in the log.

A later fact that contradicts a decision changes it: add a new row that names the one it replaces,
and add the rework to the plan as new tasks.

## Recording

Every decision gets a row in the run log before work that depends on it starts:

```markdown
| ID | Question | Decision | Why (decided as) | Affects | Cost to undo |
|----|----------|----------|------------------|---------|--------------|
| D-001 | Round prices half-up or to even? | Half-up, to 2 decimals | Retail convention; receipts must match the till (domain analyst) | F-002, F-005 | Low: one function |
```

- In a spec or plan the decision is written as the text, and listed once under Open Questions as
  `Decided without the user (D-001): <decision>`.
- The brief is not edited. Its Q&A rows stay Open and its Assumed items stay Assumed: the customer
  has not answered. `/nxv:discover update` folds real answers in later.
- A subagent returns its decisions as rows without IDs; the main session numbers them, writes
  them to the log and checks them against the rows already there. Two that conflict: the one with
  the stronger evidence in the list above stands, and the loser's work is redone.

Never record a guess as Confirmed, and never write "the customer wants" for something decided here.
