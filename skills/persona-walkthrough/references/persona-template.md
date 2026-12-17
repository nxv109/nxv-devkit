# Persona file

One file per persona, at `walkthrough.persona_path` (default `docs/personas/{name}.md`). It is
committed: a later run with the same file gives numbers that can be compared with this one. Write
it in the language the persona reads the app in, and give the data in the form that person would
type it.

## Template

```markdown
# Persona: <short name, e.g. first-time-saver>

## Who
Two to four sentences. How well they know the domain, how comfortable they are with apps, their
temperament (careful, impatient, distrustful of numbers). Age or job only where it changes how
they use the app.

## Why they open the app
What they want from it, in their own words. One or two sentences.

## What matters to them
ease, usefulness, clarity, speed

## How they behave
- Reads: <every word | headings and buttons only | skips anything longer than two lines>
- Gives up: <after 3 failed attempts on a goal | at the first dead end | never, tries everything>
- Habits: <two or three things this person does or never does>

## Uses
Phone or desktop browser (with the width), language, first time or returning.

## What they bring
The data they would enter, with real-looking values: names, amounts, dates.

## Goals
1. <a moment and a want>. Done when: <what they can see or know>.
2. <a moment and a want>. Done when: <what they can see or know>.

## Off-limits
Actions this persona must not take, beyond the skill's own list. `none` when there are none.
```

## Writing goals

A goal is a moment in the person's life and what they want out of it. It never names a feature, a
screen, a tab or a button: naming one tells the user that it exists and where to look, and the
walkthrough can then no longer show whether a new user finds it.

| Leaks the feature | A moment and a want |
|---|---|
| Use the reorder button on a past order | You want the same lunch as last Friday. Done when: the order is placed with the same dishes. |
| Open Settings and switch the currency to EUR | You moved to Berlin and think in euros now. Done when: every amount you see is in euros. |
| Add a recurring expense in the Budget tab | Your rent leaves your account on the 1st of every month and you do not want to type it each time. Done when: next month's rent is already there. |
| Test the search filters | You have 30 minutes and want a dentist near you who is free today. Done when: you know who to call. |

Rules for the list:

- Five to eight goals, in the order a person would meet them.
- The first goal is arriving: open the app for the first time and get to the point where you can
  start. Onboarding and sign-up are part of it.
- Each goal uses the data from "What they bring". Data the app cannot hold shows up as a finding
  by itself.
- Include one goal that corrects a mistake (a wrong value entered earlier, something added twice)
  and one that comes back later (close the app, reopen it, find out how things stand now). These
  two are where apps most often lose a new user.
- "Done when" is something the user sees or knows, never an internal state.
- The spec and the requirement brief may be read to find which wants the app is meant to serve.
  Their feature names stay out of the goals. A feature that no goal leads to is left for the
  sweep and the spec cross-check.

## How they behave

These lines change what the simulated user does on a screen, so two personas with the same goals
give different runs. Without them the user reads everything, tries everything and never tires,
which no real user does.

- **Reads** decides what the user may act on. A user who skips long text does not follow the
  instruction hidden in a paragraph; the walkthrough then shows whether the screen works without it.
- **Gives up** is the number of failed attempts on one goal before the user leaves (default 3). An
  impatient persona with 1 shows every dead end as a goal not reached.
- **Habits** are observable and specific: "does not scroll unless something hints there is more",
  "checks every number again before saving", "never allows a permission without a stated reason",
  "skips every tutorial", "taps the biggest button first".

Leave out traits that cannot change an action (favourite colour, hobbies).

## What matters to them

These words tag each finding and decide what the report leads with. The default four cover most
consumer apps. Replace or extend them when the persona cares about something else: trust (a
banking app), privacy (a health app), not losing work (an editor).
