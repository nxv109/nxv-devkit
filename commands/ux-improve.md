---
description: Improve the UI/UX of a feature or screen that is already built and in use. Reads its docs and code, then answers four questions - what problem it solves, how well the current UI/UX solves it, whether a better way exists, and whether the trade-off is worth the change. Stops for a decision, then hands over to /nxv:cr, /nxv:test or /nxv:spec. Writes no code.
argument-hint: "<screen code | feature name | path> [what bothers you] [URL | screenshot]"
model: opus
effort: high
---

UI/UX improvement analysis of one existing feature or screen: **NO CODE and no spec edit in this
command**. "Keep it as it is" is a valid result; do not look for a change to justify the run.

**Config:** load the project config per `${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`
(missing file or key → defaults). Below, `language`, `glossary`, `requirements.*`, `spec.*`,
`agents.*` refer to it.

`$ARGUMENTS` names the feature or screen (a code matching `spec.screen_id` when set, else its name
or a path). Empty → ask, do not pick one. A whole app or several features → ask which one first.

Not this command: a behavior the spec asks for and the code does not do (`/nxv:bug-analyze`), a
change already decided (`/nxv:cr`), a first-time user's view of the running app
(`nxv:persona-walkthrough`), a layout or accessibility audit alone (`nxv:ui-reviewer`).

---

## Action: follow this order

1. **Context** — read before asking:
   - *Docs*: the spec at `spec.path`, the brief at `requirements.path`, any README or ADR that
     names the feature. None → say so and take the purpose from the code, marked as assumed.
   - *Code*, through the `agents.code_reader` agent: the entry points that lead to the screen, the
     main task from entry to done, every state (loading, empty, error, success, no permission),
     validation, the shared components, and the sibling screens that do something similar.
   - *Recorded intent*: a spec line, a test name, a commit (`git log -S`, `git blame`) or a comment
     that says why it works this way today. Quote it with its source. An option that drops it must
     say what replaces it.
2. **Ask once**, in one round per `${CLAUDE_PLUGIN_ROOT}/references/grilling-rounds.md`, only what
   the arguments and step 1 left open:
   - What bothered you when you used it, and where? "Nothing specific" is an answer.
   - Who uses it and how often, when no document says. It decides whether saving a step matters.
   - A URL or a screenshot, when none was given. "None" is an answer.

   The user said not to ask, or answered already → go on and list what you assumed.
3. **Look at the screen** — with a screenshot, open it. With a URL and a browser tool, walk the
   main task; on a shared site ask before any step that creates, changes or deletes data. With
   neither, go on from the code and leave spacing, contrast, visual hierarchy and speed as
   **not judged**. Never describe how a screen looks from its code.
4. **Question 1: what problem does it solve?** — one sentence: <who>, when <situation>, needs
   <outcome>. State the need, not the feature ("staff must know what to restock before the shop
   opens", not "shows a stock table"). Then name the main task and how the user knows it is done.
   Docs and code disagree on the purpose → say so; it comes first in the sign-off.
5. **Question 2: is the current UI/UX a good answer to it?** — judge the main task on:
   - *Fit*: solves the whole problem, or leaves a part to memory, a spreadsheet or another screen
   - *Effort*: screens, actions and fields from entry to done, counted; data asked for that the
     system already has
   - *Clarity*: the next action is evident, labels use the user's words
   - *Feedback*: every state says what happened and what to do next
   - *Mistakes*: prevented, or undone; input survives an error
   - *Consistency*: same pattern as the sibling screens
   - *Reach*: keyboard, screen reader, small screens
     (`${CLAUDE_PLUGIN_ROOT}/references/accessibility-checklist.md`)

   Each weak point carries its evidence: **seen** (screenshot or run), **read** (`file:line`) or
   **reported** (the user). No evidence → leave it out. Rank by what it costs the user on the main
   task times how often it happens, not by how easy it is to fix.
6. **Question 3: is there a better way?** — start from the problem in question 1, not from the
   current screen. Try: remove the step, fill it in from known data, move it to where the user
   already is, do it in bulk, let the user undo instead of confirm, reuse a pattern the app has.
   Keep the 1 to 3 options that fix a ranked weak point, among them the smallest change that helps.
   Describe each as what the user does, step by step, concretely enough to picture. Nothing beats
   the current way → say so and go to step 8 with **Keep**.
7. **Question 4: what is the trade-off?** — one table, with **Keep as is** as its first row:
   `Option | User gains | Gets worse, for whom | Cost in the code | Spec change | Undo`.
   - Gains in numbers where step 5 counted them ("6 actions → 3").
   - "Gets worse" always has an entry: habits to relearn, a safeguard lost, a rare case made
     slower, another screen now inconsistent. Truly nothing → say what you checked.
   - Cost is read from the code: files, shared components and the other screens they reach, API or
     data changes, tests that encode the current behavior. No hours or days.
   - Mark a claim you did not check as `[believed]`. No invented studies, percentages or "users
     prefer".
8. **Is it worth it?** — one verdict:
   - **Change**: the gain lands on the main task, for people who do it often or fail at it, and
     outweighs what gets worse
   - **Small fix only**: the weak points are real, the larger option costs more than it returns
   - **Keep**: the current way fits, or the gain is taste, rare, or cancelled by what gets worse

   Give the reason in one or two lines, the fact that would flip it, and how to tell after release
   that it helped (something countable: actions, errors, support requests). When the verdict hangs
   on whether new users understand the screen, say that neither the code nor someone who built it
   can settle that, and suggest `nxv:persona-walkthrough`.

## Reply

- Read source files via the `agents.code_reader` agent, do not use `Read` directly.
- Reply in `language`; when `glossary` is set, follow it for technical / UI / domain terms.
- Write for a reader who was not in the session, per
  `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`. State each fact once.
- Order: **In short** (3 to 5 sentences: the verdict first, why, what is left to decide), then the
  four questions as headings, in order:
  1. The problem: step 4, two or three sentences.
  2. The current UI/UX: what works in one line, the weak points ranked, five at most, then one line
     for what was not judged.
  3. Better ways: the options as the user's steps.
  4. The trade-off, and whether it is worth it: the table, then the verdict.
- A bug found on the way is one line pointing to `/nxv:bug-analyze`, not a weak point.
- End with the NUMBERED sign-off points, each with your recommended answer and worded so "yes"
  accepts it (format: `grilling-rounds.md`): the option to take, each assumption that would change
  the verdict, each recorded intent the option overrides. Then STOP. Verdict **Keep** with nothing
  open → no list; end on what would flip it.

## After sign-off

The user keeps the current way → STOP. Otherwise ask with `AskUserQuestion` whether to go on with
the next step, "Not yet" as the other option:

- **The option changes something a spec states or leaves open** → `nxv:cr` via the `Skill` tool.
  `args`: source "UI/UX improvement, <date>", requested by internal, the screen, the agreed
  behavior, and the problem from question 1 as the why.
- **No spec, small** (one screen, no API or data change) → `nxv:test` via the `Skill` tool, with the
  screen, the agreed behavior, the files to change and the tests that encode the current behavior.
- **No spec, larger** → give the line to type: `/nxv:spec` with the problem, the agreed option and
  what stays out of scope.

NEVER start implementing from this command.
