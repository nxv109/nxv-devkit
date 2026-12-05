---
name: brainstorm
description: Use when a decision has two or more real options with trade-offs and someone has to pick one - web or app, build or buy, which vendor or integration, what to cut from phase 1, which architecture or data approach. Use when asked "should we do X or Y", "what are the options", "trade-offs", "help me think this through", "stress-test this approach", or when requirement discovery or a spec hits a fork the requirement alone does not settle.
---

# Brainstorm

## Overview

Help a person make one decision well: frame it, widen the options, compare them honestly, and
leave a record of what was chosen and why. You advise; the person decides. Agreement is not the
job — a recommendation that holds up is.

## When to Use

- A choice with at least two viable options and real costs on each side
- A first idea that has not been challenged yet ("let's just use X")
- A fork inside `requirement-discovery`, `spec-driven-development` or a plan

**When NOT to use:** the answer is a fact you can look up (look it up), only one option is viable
(say so and why), or the requirement itself is still unclear (`requirement-discovery` first —
comparing solutions to an unknown problem is guessing).

## The Process

### Step 1: Frame the decision

Read what exists first: the brief or spec, the code, the constraints already stated. Then write
the decision as one question with what bounds it:

```
DECISION: How might we let shop staff check stock on the floor?
BOUNDS: launch in 3 months · 2 developers · stock data lives in the existing ERP
REVERSIBLE: partly — the client choice is hard to undo after launch
```

Missing a bound that changes the answer (deadline, budget, who maintains it)? Ask in one round per
`${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md`, then continue.

### Step 2: Challenge the framing

Before solving, test the question: is this the real decision, or a symptom of another one? What
is being assumed without evidence? Would doing nothing, or doing less, be acceptable? If the
framing is wrong, say so and propose the better question before going on.

### Step 3: Widen, then narrow

Generate options privately with a few lenses: the simplest version that still solves it, the
opposite of the first idea, removing the hardest constraint, reusing what already exists, what an
expert in the domain would find obvious. Drop the weak ones: anything that works against the
goal or that the constraints already rule out.

Keep **2 to 4** genuinely different options, always including the minimal one. Sketch each
concretely enough to picture in this project, not as a generic pattern name.

### Step 4: Compare

One table, criteria picked for this decision (usually from: cost to build, cost to run, time,
risk, complexity, reversibility, team skill, fit with what exists, user value):

```
| Criterion       | A: PWA on existing web | B: Native app | C: Handheld scanner + ERP |
|-----------------|------------------------|---------------|---------------------------|
| Time to launch  | ~6 weeks [verified: …] | ~4 months     | ~3 weeks [believed]       |
| ...             |                        |               |                           |
```

Mark what you checked (`[verified: source]`) apart from what you believe (`[believed]`). An
unknown that would change the ranking is named as such, with how to find out.

### Step 5: Pre-mortem the front-runner

Assume the leading option failed a year from now. Write the two or three most likely reasons and
what would reduce each. A risk with no mitigation is said plainly.

### Step 6: Recommend

```
RECOMMEND: A — <one or two lines of why, tied to the bounds>
CHEAPER PATH: <a lower-cost route if one exists, or "none">
WOULD CHANGE MY MIND: <the fact that would flip it, e.g. "offline use is required">
```

Be direct. If every option is weak, or the decision is premature, say that instead.

### Step 7: The person decides, then record it

Ask which option they take. "Whatever you think" is not a decision: restate the recommendation
and ask for an explicit yes. Then record it:

```markdown
### D-<n>: <decision title> (<date>)
- **Context:** <the question and its bounds>
- **Decision:** <the option chosen>
- **Alternatives:** <each other option, one line on why not>
- **Consequences:** <what this commits us to, what it rules out, risks to watch>
```

Where it goes: the Decisions section of the requirement brief when called from discovery; the
spec's decision notes when called from a spec; the project's ADR folder when one exists (follow
its numbering and format); otherwise in the reply, and offer to save it.

## Common Rationalizations

| Rationalization | Reality |
|---|---|
| "The first idea is fine, no need for options" | Unchallenged first ideas are where expensive mistakes hide. Two options minimum, one of them minimal. |
| "More options is more thorough" | Ten shallow options hide the real trade-off. Keep 2 to 4 that differ. |
| "I'll stay neutral and let them choose" | Neutral is unhelpful. Recommend one and say what would change your mind. |
| "Estimates are rough anyway, skip the labels" | Unlabelled guesses read as facts. Mark verified vs believed. |

## Red Flags

- Options that are variations of one idea
- No minimal or do-nothing option considered
- A comparison with no verified facts in it
- A recommendation without the condition that would flip it
- A decision taken but not recorded

## Verification

- [ ] The decision is one question with its bounds and reversibility
- [ ] The framing was challenged before options were generated
- [ ] 2 to 4 distinct options, including the minimal one, compared in one table
- [ ] Verified and believed points are labelled
- [ ] The front-runner has a pre-mortem
- [ ] The person chose explicitly and the decision record was written
