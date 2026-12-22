---
description: Analyze a QA bug before fixing — understanding, scope, spec cross-check, reproduction on the app, fix proposal. Stop and wait for sign-off, do NOT write code.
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

1. **Understanding** — state two things in one sentence each, from the ticket and its
   attachments:
   - **Bug**: on <screen>, in <environment>, when <action>, <observed> happens instead of
     <expected>.
   - **Fix goal**: after the fix, <expected behavior> holds and <what must not change> stays as
     it is. Taken from QA's Expected; step 3 checks it against the spec.

   Look up facts first (ticket, attachments, glossary). Then check for ambiguity. The reading is
   ambiguous when any of these holds:
   - Observed or Expected names no value, message or screen state ("wrong", "does not work").
   - The steps skip an action or leave out a precondition (data, account, role).
   - Observed equals Expected, or either contradicts the steps or an attachment.
   - The ticket holds several symptoms, which may be several bugs.
   - A word has two readings (a date range with the end day in or out).
   - Expected is a wish and not a behavior ("faster", "nicer"), which may be a CR.

   Ambiguous → STOP before step 2 and ask in one round per `grilling-rounds.md`. Each question
   is a yes-sentence naming the reading you hold ("I read it as: the 30th is missing from the
   results. Right?"), with the other readings as options and a recommended answer. Do not ask
   what the ticket or code already answers. When the answers show the Expected is new behavior,
   stop: it is a new requirement, not a bug. Point to `/nxv:cr` when a spec exists, else say so
   and leave it to the user. Not ambiguous → state both sentences and go on.
2. **Scope** — which side does the bug belong to: which repo / `layers[]` entry (frontend,
   backend, native iOS·Android, SDK…) or the QA environment? Show evidence in the code, do not guess.
3. **Spec cross-check** — find the spec, then quote the exact relevant lines (with `file:line`).
   Answer directly: is QA's bug description CORRECT, or did QA misread the spec?
   - *Spec at `spec.path`*: use it.
   - *Not there*: look in the ticket (links, attachments), then ask the user in one question: a
     path, a URL, or "none". A spec outside the repo (Confluence, Notion, Google Docs, Figma, a
     wiki): read it through a connector when one is connected, otherwise ask the user to paste the
     relevant part. Quote it with its source link in place of `file:line`. A README or any other
     document is not a spec.
   - *No spec*: write "no spec" (not "spec silent"). The Expected agreed in step 1 is the only
     source; take it as the target and go on. Do not suggest `/nxv:spec` or a CR.
   - *Spec found but silent on this case*: state "spec silent" explicitly.

   **Recorded intent** — before calling the current behavior wrong, look for a record that it is
   deliberate: a test whose name states the rule, the commit that wrote the line (`git log -S`,
   `git blame`), a comment naming a constraint, an ADR. Found → quote it with its source and make
   it a sign-off point (keep the decision, or change it with a CR when a spec exists); do not call
   it a bug on your own.
4. **Reproduce on the app** — run the Steps to reproduce on the real app and compare with
   Observed. This changes nothing in the project: no code edit, no file added to the repo.
   Skip it, and say why, when step 3 found that QA misread a clear spec, or found recorded
   intent for the current behavior. Pick the method by the Environment field and the scope
   from step 2:
   - *Web* (desktop · tablet browser): Playwright on the site where QA saw it when the ticket
     names one (staging, for example, from the project's `e2e` sites), else on the local build.
     On a shared site, ask before any step that creates, changes or deletes data. Browser MCP if
     connected; otherwise a temporary script in the scratchpad
     using the `playwright` package in `<verify.playwright_dir>/node_modules`. Chromium for
     Chrome·Edge, WebKit for Safari·iPad. Keep a screenshot, the console errors and the failing
     requests.
   - *Native · WebView*: look for a device with `adb devices` (Android: emulator or USB device)
     or `xcrun simctl list devices booted` (iOS Simulator, macOS only). Ask which build to use
     (flavor, scheme, version) and ask before installing it or clearing app data. Keep a
     screenshot (`adb exec-out screencap -p`, `xcrun simctl io booted screenshot`) and the log
     (`adb logcat`).
   - *SDK*: through the sample app or a test harness; ask the user where it is. Do not invent one.
   - *Backend with no UI or client path to run*: skip this step, step 5 covers it.

   End with exactly one result: **reproduced** (with the evidence), **not reproduced** (with the
   reason: QA wrong, other environment, other data, build differs), or **not runnable here** (with
   the reason: no device, no build, no site, tool missing). Not reproduced is a sign-off point.
   Never write "reproduced" or "tested OK" unless it was run.
5. **Locate in code** — trace the real path through the source, point to the line causing
   the bug. Use the evidence from step 4 (console error, failing request, log line) to narrow it.
   The failing line may only be where a wrong assumption from upstream shows up (a shared helper
   with a wrong contract, a model that allows an invalid state, a rule enforced in one place and
   missing in another). Then name that level as the cause, with its `file:line`, not the line that
   throws.
   Cannot pin one line → list 3–5 ranked hypotheses instead, each falsifiable: "If <X>
   is the cause, then <changing Y> makes the bug disappear / <changing Z> makes it worse." The
   user may re-rank them; `/nxv:test` confirms the top one with a red test before fixing. Do not
   present a guess as the cause. Add **Why now**: the commit that introduced it (`git log -S`,
   `git bisect`), or "broken since written, path never exercised before".
6. **Fix proposal** — decide first whether the bug can be fixed.
   - *Cannot be fixed* (by this team, in this repo, now): give no options. State the reason
     at the level of behavior, so it can go to the ticket as written. Name its kind:
     the cause sits outside our code (OS, browser, third-party SDK, another team's backend),
     with the evidence; it needs a product or spec decision not yet made; it cannot be
     reproduced or the evidence is too thin (say what is missing); or the cost and risk are out of
     proportion (say what it would touch). Then: what blocks it, who or what unblocks it, and a
     workaround, or "none".
   - *Can be fixed*: find the ways to fix it across levels: at the cause, at the caller or
     boundary, a guard at the input or UI, config or data. Always include the fix at the level where
     the cause sits, even when it widens the impact range, changes a contract, a signature or the
     data model, or breaks callers: that is the option a narrow patch is judged against. List only
     real options; do not pad. One real option (a one-line cause usually has one) → one line: the
     change, its impact range, and why no fix at a deeper level (shared helper, contract, data
     model) fits. Two or more → compare in a table: option · what changes · removes the cause or
     hides the symptom · fixes every caller or only this screen · impact range, and what breaks ·
     regression risk. Impact range is read from the code (callers, screens sharing it, data or API
     contract, platforms), not guessed.
   - *Choose*: an option qualifies only if it meets the Fix goal and removes the cause from step 5
     (when step 5 left hypotheses, it targets the top one; say so). An option that only guards the
     symptom (a check at the screen, a special case for this input, a copy of the logic) does not
     qualify while the cause sits in code other callers share, unless the cause cannot be fixed now
     (say why, and name the debt it leaves). Among those that qualify, pick the most correct:
     the rule lives in one place, no caller keeps the wrong behavior, no invalid state stays
     representable. The impact range is the cost of that option, not a reason to choose another:
     list what it breaks and what must change with it (callers, data migration, other repos), and
     let the sign-off decide whether to pay it. Tie on correctness → smaller impact range, then
     fewer files, then the one easiest to revert. Give one line on why each of the others lost. An
     option that deviates from the spec is marked and goes to step 8. The chosen option is a
     sign-off point; the user may pick another.
7. **Cross-platform** — find where the platform matters, from the code and the option chosen in
   step 6. Check only the dimensions the code branches on or shares: OS · browser engine
   (Chromium · WebKit) · WebView · breakpoint (desktop · tablet · phone) · layer (frontend,
   native, SDK, backend); for an SDK or backend, each client that uses it. Look for platform
   branches (OS checks, `#if`, user-agent checks, media queries, per-platform files) on the bug's
   path and on the fix's path, and cite `file:line`.

   No platform branch on the bug's path or the fix's path → one line with the search that shows
   it (what was searched for, `file:line` of the shared path) and no table; the To verify list
   below still applies. Otherwise answer two questions per platform: does the bug occur there,
   and does the chosen fix change behavior there. Put it in a table: platform · bug occurs · fix
   changes it · basis · status.
   Status describes the "bug occurs" answer and is one of:
   - *Verified*: run in step 4, with the device or environment name.
   - *Inferred*: from the code, with the evidence. A shared path with no platform branch is
     "same code path, expected the same", still Inferred.
   - *To verify*: neither run nor settled by the code.

   "Fix changes it" is always Inferred, since the fix is not written yet; `/nxv:test` verifies it.

   Then list **To verify** as the smallest set that covers each distinct code path, not every
   device. Each item: device · OS · browser · breakpoint, the steps, the expected result. It is the
   retest list for `/nxv:test` and for the fix report.

   Add the **shared screens** the chosen option's impact range names (step 6): each other screen or
   feature that reaches the code the fix changes, with `file:line`. One item per distinct path, marked
   `Regression`: the screen, the steps that use the shared code, the expected result (its behavior
   is unchanged, except what the fix itself changes there on purpose: say which). Pick the steps
   from the code, not from the bug. None share it → write "no shared screens" with the basis.

   NEVER write "tested OK on <platform>" unless it was actually run. Step 6 said it cannot be
   fixed → fill only the "bug occurs" column.
8. **Spec deviation** — only when a spec exists (step 3). If the fix must deviate from the spec
   or design: stop, state the deviation + reason clearly, write "CR owed" for the user to confirm
   with the `spec.owner_role`; once confirmed, `/nxv:cr` writes it into the spec. No spec → skip
   this step.

## Constraints

- Read source files via the `agents.code_reader` agent, do not use `Read` directly.
- Reply in `language`; when `glossary` is set, follow it for technical / UI / domain terms.
- Write it for a reader who was not in the session, per
  `${CLAUDE_PLUGIN_ROOT}/references/plain-writing.md`: open with "In short", whose first two
  lines are the agreed **Bug** and **Fix goal** from step 1.
- The steps are how you work, not the headings of the reply. Write the reply in this order, and
  state the cause once, with its `file:line`:
  1. **In short**: Bug, Fix goal, the cause, what is open.
  2. **What the checks found**: steps 2 to 5 appear only when they change the conclusion or need a
     sign-off: QA misread the spec, spec silent, recorded intent, a bug that did not reproduce, a
     scope outside the expected repo, hypotheses instead of one line. Otherwise two lines at most,
     not one bullet per step: the spec quote or "no spec", and reproduced / not reproduced / not
     runnable here with the reason. Leave out what does not change the fix (environment, scope when
     it is the obvious repo).
  3. **Fix**: step 6 (one line, or the table), the chosen option and why each other lost.
  4. **To verify**: step 7, with the shared screens.
  5. **Sign-off**: the numbered list.
- End with a NUMBERED list of the points the user needs to sign off on, each with your
  recommended answer and worded so "yes" accepts it (format: `grilling-rounds.md`), then STOP.

## After sign-off

Step 6 said the bug cannot be fixed → STOP after sign-off: do not ask about `/nxv:test`, and do not
post anything to the ticket. The written reason stays in the analysis for the user to paste.

The agreed option changes a contract, migrates data, or touches many callers or repos → STOP after
sign-off and give the line to type: `/nxv:plan` with the ticket ref and the agreed option, so the
plan sequences the change. `/nxv:plan` is user-invoked only; do not call it yourself.

Otherwise, once the user has signed off on every point (or no points remain to sign off), ask with
`AskUserQuestion`: "Run `/nxv:test` to fix it now?"

- **Run /nxv:test (Recommended)** → invoke the `nxv:test` skill via the `Skill` tool. `args` include:
  the normalized ticket ref, screen, environment (device / OS / browser), the agreed fix
  direction (files to change + test cases to write), the **To verify** list from step 7.
  `/nxv:test` uses this conclusion directly, without re-analyzing.
- **Not yet** → STOP, remind the user to type `/nxv:test` when ready.

NEVER invoke another bug-triage skill on your own (one that re-runs triage and investigation
and opens its own PR) — the analysis above is the triage. The PR comes from `/nxv:test`,
which asks before opening it, after the tests are green and verified.
