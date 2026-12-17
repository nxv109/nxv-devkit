# Walkthrough report

Written to `<run folder>/report.md` in `language`. The readers are the developers and the product
owner, who were not in the session. Screenshot paths are relative to the run folder. Follow
`${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`.

## Template

```markdown
# User walkthrough: <app> <version> as <persona>

<date> · <device or browser, OS, screen size> · start state: <fresh | as found> · build: <debug | release | staging | production>
Persona: <path of the persona file> · Passes: goals, sweep, spec cross-check

## In short
Three to six sentences: would this user keep using the app and why (the persona's verdict), the
goals finished out of the goals tried, the worst finding with its screen, and what is still open.

## Goals
| # | Goal | Result | Actions | Direct | Screens | Where it went wrong |
|---|------|--------|---------|--------|---------|---------------------|

"Actions" is every tap, typed field, swipe and back on the first try. "Direct" is the same goal
without the wrong turns: the gap between the two is what the screens cost a new user.

## Findings

### Blockers
**F1 · <screen> · goal <n>**
- What happened: <from the user's report>
- The user expected: <from the user's report>
- Steps: 1. <step> 2. <step> 3. <step>
- Evidence: ![](041-g3-save.png)
- Affects: <ease | usefulness | clarity | speed>
- Suggestion: <the organizer's proposal, one or two sentences>

### High
### Medium
### Nits

## Found by testing, not by the first-time user
Findings from the sweep (odd input, back, rotation, dark mode), same fields as above.

## In the spec, not found by the user
| Feature (spec section) | Goals pass | Sweep | Note |
|---|---|---|---|

## Worked well
## Missing for this user

## Limits
- The user was simulated. Even when told to behave like the persona, it reads more carefully,
  tires less and forgives more than a person, and it knows common UI conventions. Real users will
  have more trouble than this report shows, not less.
- Not judged: animation and smoothness, touch feel, sound and vibration, real elapsed time.
- Screens not reached: <list, each with the reason>
- Driver limits in this run: <tool misses, text that could not be typed, blocked screenshots>
```

## Rules

- "What happened" and "The user expected" come from the persona's report, unchanged in meaning.
  "Suggestion" is the organizer's and is the only place a fix is proposed.
- A finding keeps its place only when its screenshot was opened and shows what the finding says.
- Opinions about looks or usefulness with nothing observed behind them go under "Worked well" or
  "Missing for this user" as the persona's view, never under Blockers or High.
- Leave out a section that has nothing in it, except "Limits".
- A pass with no findings is reported as what it covered (the goals run, the screens reached),
  never as "the app has no problems".
- Never write the test account, its password or any personal data seen on the device.
