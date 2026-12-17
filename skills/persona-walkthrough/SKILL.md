---
name: persona-walkthrough
description: Use when someone wants a running app tried the way a real user would use it, with feedback for the developers - "act as a first-time user", "use the app as a customer would and tell us what is hard", "user feedback on this build", "usability walkthrough", "is it easy to use" - for a web app in a browser, an Android app on a device or emulator, or an iOS app on a simulator. A simulated user (a persona with its own goals and data, kept away from code and specs) works through the goals on the real app, then the remaining screens are swept. The result is a report with actions counted per goal and findings ranked by severity, each with a screenshot and steps. Not for checking a PR against its check items (test-pr-e2e), not a layout or accessibility audit of a page (ui-reviewer), not a bug reproduction (bug-analyze).
argument-hint: "[persona name] [URL | Android package | iOS bundle id]"
---

# Persona walkthrough

## Overview

A persona walkthrough puts a simulated user in front of the running app. The user is a
**persona**: a person with a reason to open the app, things they care about and their own data. A
subagent plays the persona and knows the app only from the screen. This session is the
**organizer**: it may read the spec and the code, and passes none of it on.

It shows where a new user gets stuck, how many actions each goal costs and which features they
never find. It is not a test with real people. The simulated user reads every word on a screen,
never gets bored and knows common UI conventions, so its observations (dead ends, action counts,
wrong values, crashes) are the result and its opinions are leads.

## When to use

- Before a release, to see the build the way a new user will
- After a flow was redesigned, to compare the action counts with the earlier run of the same persona
- When the team asks "is this easy to use" and nobody outside the team has tried it

**When NOT to use:** verifying a PR's check items (`test-pr-e2e`), a responsive or accessibility
audit of a page (`nxv:ui-reviewer`), reproducing a reported bug (`/nxv:bug-analyze`), an app that
cannot be run here (no review is written from reading code).

## Ground rules

- **The persona never sees what a user would not.** Its brief holds the persona, the goals, the
  driver and the limits. No spec text, no feature list, no screen names, no file paths.
- **Goals are wants, not features.** "Your rent leaves on the 1st and you do not want to type it
  every month", not "add a recurring expense". A goal that names a feature tells the user it
  exists and where to look.
- **Nothing is reported from reading code.** No device, no build or no browser tool means "not
  runnable here": say what is missing and stop.
- **The user's device and data come first.** Step 2 asks before anything can change them.
- **Project values come from the config** (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`):
  `walkthrough.persona_path`, `walkthrough.dir`, `spec.path`, `requirements.path`, `language`.

## The process

### Step 0: Persona

Find the persona files (glob `walkthrough.persona_path` with `*` for `{name}`).

- The argument names one: read it. Several exist and none is named: ask which.
- None exists: draft one with the user from `references/persona-template.md`. Ask who the user is,
  why they open the app, what they bring, what matters to them and how they behave (how much they
  read, when they give up). The requirement brief and the
  spec may be read to see which wants the app is meant to serve; their feature names stay out of
  the goals. Show the draft and save it only after an explicit yes.
- An existing file: check each goal against the template's "Writing goals". A goal that names a
  feature, a screen or a control gets a proposed rewording before the run, the user's call.

### Step 1: Target and driver

| Target | Driver | Needs |
|---|---|---|
| A URL | A browser tool connected to the session | Playwright MCP, Chrome DevTools MCP or Claude in Chrome |
| An Android package | A mobile driver tool connected to the session, else `adb` | A device or emulator in state `device`, the build installed; raw `adb` types ASCII only |
| An iOS bundle id | A mobile driver tool or `idb` | `xcrun simctl` alone only launches and takes screenshots |

Read `references/drivers.md` for the platform, run its probe, and record the device or browser,
the OS, the screen size and the app version. No target in the arguments: propose one from the repo
(an `applicationId`, a bundle id, the dev or staging URL) and confirm it. Something missing: say
what to fix (unlock the device and accept USB debugging, install the build, connect a browser
tool, use a build that allows screen capture) and stop until it is there.

### Step 2: Safety gate

One `AskUserQuestion` round before anything touches the app:

1. **Which build or site.** A debug build or staging (Recommended), or the release build or
   production. On production, or on a build that holds the user's real data, goals that create,
   change or delete data run only when the user says so here; otherwise they are listed as
   `blocked: needs approval`.
2. **Start state.** As found, or fresh. Fresh clears the app's data on that device (a new profile,
   for a browser): name what is lost and that it cannot be undone. Never clear without this yes.
3. **Sweep.** With rotation and dark mode (two device settings changed, then put back) / without
   them / no sweep.

When the app needs a login, ask the user for a test account. It goes into the brief only: never
into the persona file, the report or a screenshot name.

Off-limits in every run: paying with real money, a message or invite to a real person, deleting an
account, changing a password, anything outside the target app. The persona file may add more.

### Step 3: Goals pass

Run folder: `<walkthrough.dir>/<persona>-<YYYYMMDD-HHMM>/` (default dir `.walkthrough`). At first
use add the dir to `.git/info/exclude`: screenshots of a real device can show personal
notifications.

Dispatch `nxv:persona-user` in the foreground (the user approves its driver commands), mode
`goals`. The brief contains exactly:

- the persona file, whole
- the platform's "For the brief" part of `references/drivers.md`, with the real ids
- the target, the device facts, the start state and the run folder
- the budget (default 40 actions per goal) and the off-limits list
- the test account, when there is one

Before sending, reread the brief as the persona and remove anything a first-time user would not
know. Clear the app's data now if Step 2 said fresh.

### Step 4: Sweep pass

Unless Step 2 said no sweep: dispatch a second `nxv:persona-user`, mode `sweep`, with the same
brief minus the goals, plus the "Screens reached" list of Step 3, the allowed extras and a budget
(default 150 actions). The app stays in the state the goals pass left.

### Step 5: Spec cross-check (organizer only)

With a spec at `spec.path` or a brief at `requirements.path`: list each user-facing feature and
mark it reached in the goals pass, reached only in the sweep, or not reached.

- Reached only in the sweep: a "hard to find" finding. High when one of the persona's goals needed
  it, else Medium.
- Not reached at all: confirm that this build has it (the code, or ask) before reporting it under
  "In the spec, not found by the user". A feature the build does not have is left out.

No spec: skip the step and say so in the report.

### Step 6: Check the evidence

- Open (Read) the screenshot of every Blocker and High finding. Keep the finding only when the
  picture shows what it says: the labels and messages it quotes, and every number it gives.
- Remove what the persona could not have known: a finding that names a feature, a screen or a
  term that appears on none of the screens reached came from outside the run.
- A rank needs its three facts (on a goal's path, a way through, every time). Lower a Blocker
  whose goal ended `done`.
- Remove what the driver caused: a tool miss reported as an app problem, text the driver could not
  type, a screenshot the screen blocked. List these under Limits.
- Goals table: Direct is never above Actions; a `gave up` row names the screen.

### Step 7: Report

Write `<run folder>/report.md` in `language` from `references/report-template.md`. Add a
Suggestion to each finding: yours, kept apart from what the user saw and expected. Then run
`python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <report.md>` and fix
every FAIL.

Show the user the "In short" part, the goals table, the Blockers and High findings, and the path
of the report. Post nothing. When the user asks for tickets, each finding goes through
`issue-tracker` after they confirm the list.

## Common rationalizations

| Rationalization | Reality |
|---|---|
| "The device is not connected, I'll review the screens from the code" | That is a code review. Say "not runnable here" and what to fix. |
| "I'll put the feature list in the brief so nothing is missed" | Then the user finds everything. Missed features are the sweep's and the cross-check's job. |
| "The goal is clearer if it names the button" | The button's name is the thing being tested. |
| "It is the debug build, clearing its data needs no question" | The user may keep data there. Ask once in Step 2. |
| "The persona liked the design, that is a finding" | An opinion with nothing observed behind it goes under "Worked well", not under a severity. |

## Red flags

- A brief that quotes the spec, names a screen or lists the app's features
- A finding with no screenshot, or a screenshot nobody opened
- Tool misses counted as actions, or elapsed time reported as a measure of speed
- App data cleared, or a setting changed, without the Step 2 answer
- A report with no Limits section

## Verification

- [ ] The persona file exists, and every goal is a moment and a want with a "done when"
- [ ] The probe ran and the report names device or browser, OS, screen size and app version
- [ ] Step 2 was answered before the first action on the app
- [ ] Each pass ran in its own `nxv:persona-user` with a brief free of spec and code
- [ ] Every Blocker and High finding has a screenshot that was opened and shows it
- [ ] Device settings changed for the sweep are back to what they were
- [ ] The report says what was not judged and which screens were not reached
