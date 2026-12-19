# Value Check

Run it in the first grilling round of Phase 1, before any spec content. It makes the Objective
say what the user gets, so the spec builds what someone needs and not only what someone named.

Skip it for a change with no user-visible behavior (refactor, dependency bump, CI, tooling): the
Objective then says in one line why the team needs it.

## With a requirement brief

The brief (from `/nxv:discover`) already settled the why. Do not ask it again.

- Find the brief's Goals and Function List rows this feature serves. The Objective names them:
  `Serves: "managers see stock-outs before opening" (Goals) · F-004`.
- Each Success Criterion traces to that goal's signal or to the function's "Done when". A
  criterion that traces to neither is scope the brief did not ask for: ask about it.
- The feature serves no goal and is not in the Function List: say so as the first question of
  the first round, and let the user choose: add it to the brief (a goal is missing), park it, or
  spec it anyway as their call, recorded in Open Questions.

## Without a brief

The Objective holds four lines, each confirmed by the user or written as your hypothesis for them
to correct:

- **Problem:** what goes wrong for the user today, in their words, not the feature's name
- **Who and when:** which user hits it, in which moment
- **Outcome:** what they can do after this ships, and the signal that shows it (a number, or an
  action they could not do before)
- **Not doing:** what stays out, so the work does not grow past the problem

A request that names a solution ("add an Export button", "add a filter") gets one question in the
first round: what the user is trying to do with it and what goes wrong today. Your recommended
answer is your best guess at that problem, so a "yes" is quick. When the answers still name no
user outcome, say so plainly and let the user choose: spec it as asked with the gap in Open
Questions, or run `/nxv:discover` first when the goal and the users are both unknown.

## Example

REQUEST: "Add an Export to CSV button on the Orders page"

```
**Q1. What the export is for**: What does the user do with the file, and how do they do it today?
→ Recommended: finance pulls last month's orders into a spreadsheet to reconcile payments, and
today copies them by hand page by page. If so, the export takes a date range, not only the rows
on screen.
```

The answer changes the scope: a date range and every page, not a button that dumps one table view.
