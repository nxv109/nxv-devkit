# Changelog

## Unreleased

- New command `/nxv:ux-improve <screen or feature>`, for a feature that is built and in use: reads its
  docs and code and answers four questions (what problem it solves, how well the current UI/UX solves
  it, whether a better way exists, whether the trade-off is worth it). Weak points carry evidence,
  options are compared with keeping it as is, and "keep" is a valid verdict. Writes no code; after
  sign-off it hands over to `/nxv:cr`, `/nxv:test` or `/nxv:spec`. New evals
  `ux-improve-fires-on-improve-request`, `ux-improve-answers-four-questions`,
  `ux-improve-keeps-recorded-safeguard`, `ux-improve-follows-input-past-the-screen` and
  `ux-improve-heldout-no-docs`.
- `create-pr`: the PR body has a `Refs:` line under `Ticket:` with the parent issue of the GitHub
  ticket, or the ticket itself when it has no parent, so `/nxv:release-issue` can fill its Issue and
  Story columns. A Redmine ticket or no ticket gets no `Refs` line. New eval
  `create-pr-refs-parent-issue`.
- `/nxv:release-issue --refresh` and `/nxv:release-review` read an artifact in both responses GitHub
  documents (flat, or nested under `artifact`). Before, the nested one was read as an empty text:
  `--refresh` rewrote every artifact and lost its ticks, and `/nxv:release-review` found no PR
  checklist artifact. A response without a body now stops the run.
- `/nxv:release-issue` re-run on an issue already made: the collect step takes `--issue N` and uses the
  release PRs of that issue's table in any state, so merged release PRs no longer send it back to
  round 1. When the table still says `pending`, it names the release PRs merged since the issue was
  made, and `--release-pr` takes the confirmed ones.
- `/nxv:release-issue`, infra PRs: a repo of the scope that is neither a target nor in
  `release.issue.infra_repos`, or that cannot be read, is asked about. An issue whose PRs are all in
  infra repos gets one box in the new Target list section "Infra only" instead of "Not in this
  release". New eval `release-issue-asks-undeclared-infra-repo`.
- `/nxv:release-issue`, Issue and Story columns: `Refs owner/repo#n` (or a URL) inside a sentence is
  read, and a reference in a `(...)` note of a `Refs` line no longer counts. An issue without a
  `[Story]` sub-issue gets the `[Story]` issues of the release issue's repo whose title names it.
- `/nxv:release-issue`: the Target list has a Story column right of Issue, with the sub-issues of the
  issue whose title starts with `[Story]` (any case). The Issue column now comes from the `Refs` line
  of the PR body. A PR without `Refs`, or an issue without a story, shows `Not found`; rows without an
  issue, and an issue of the scope that `Refs` replaces, are warned. New eval
  `release-issue-story-from-pr-refs`.
- `/nxv:release-review` asks where the result goes before it writes anything: the release issue
  (the "Pre-release checklist" part of the PR's "PR checklist" artifact), the PR body, or nowhere.
  On the release issue an OK item is ticked and an NG item stays unticked with its note below it
  (new script `update-issue-checklist.py`). `/nxv:release-issue --refresh` keeps those notes. New
  eval `release-review-asks-destination`.
- `/nxv:release-issue`: the "3. Production deploy" artifact no longer has the step "BE: create a
  backup branch from the production branch". Each BE repo now starts at "merge and deploy".
- `/nxv:bug-analyze` and `/nxv:cr` no longer pick the fix with the smallest impact range by default.
  Step 6 of `/nxv:bug-analyze` always lists the fix at the level where the cause sits, even when it
  changes a contract or breaks callers, and drops an option that only guards the symptom while other
  callers share the cause. Among the rest it picks the most correct (the rule in one place, no
  caller keeps the wrong behavior); impact range is listed as that option's cost for the sign-off
  and breaks a tie only. Step 5 names the upstream level as the cause when the failing line is only
  where it shows. A fix that changes a contract, migrates data or touches many callers ends with
  the `/nxv:plan` line instead of `/nxv:test`. `/nxv:cr` gets a new step 5, Approach: change the
  rule where it lives or special-case one screen, with what breaks for each, and Size now rates the
  chosen approach. New evals `bug-analyze-fixes-cause-not-symptom` and `cr-picks-correct-approach`.
- `/nxv:test` now retests the screens that share the code a bug fix changes. `/nxv:bug-analyze`
  step 7 adds them to the To verify list as `Regression` items, one per distinct code path, each
  with the steps that use the shared code and the expected result "behaves as before" (or writes
  "no shared screens" with the basis). `/nxv:test` step 2 runs them with the bug's own
  environment and the platform items, and names their screenshots by screen. Without a list it
  behaves as before, except the change the item says the fix makes there. New eval
  `bug-analyze-lists-shared-screens`.
- `/nxv:bug-analyze` output is shorter. The reply follows a fixed order (In short, what the checks
  found, Fix, To verify, Sign-off) instead of one section per step, and the cause appears once.
  Steps 2 to 5 show up only when they change the conclusion or need a sign-off, otherwise one
  line. A single real fix gets one line instead of a table, and code with no platform branch gets
  one line instead of a platform table. On the eval case with a one-line bug, the reply was about
  7,100 characters before this change and 3,950 to 4,580 over three runs after it; the eval
  fails a reply over 5,000.
- Replies and dialogs in a language other than English read less like a translation. New section
  "In a language other than English" in `references/replies-and-questions.md` and one line in the
  session writing-rules hook: write each sentence from its meaning instead of word for word from
  the English text a command quotes, and keep technical and domain terms in English (PR, commit,
  branch, deploy, unit test) unless the project's `glossary` translates them. The section lists
  the Vietnamese tells with a rewrite each (passive with "được … bởi", "nó" for a thing, "một
  cách", "tiến hành" before a verb). Nothing checks chat; the rule alone is in place.
- New command `/nxv:auto [brief or PRD]`, run only when you type it: the unattended mode of the
  chain. It takes a requirement brief to a built app on a branch without asking anything on the
  way: a foundation spec, one spec per function (Must, Should, then Could), one plan, then build,
  review and test in batches. Typing the command is the approval; `/nxv:spec`, `/nxv:plan`,
  `/nxv:build` and `/nxv:test` keep their stops.
  - An open point (an Open or Assumed item in the brief, a question a skill would ask) is decided
    the way a practitioner of that field would decide it and logged with its reason in
    `auto-run.md` beside the brief (`references/autonomous-decisions.md`). The brief is not
    edited: its questions stay Open for the customer.
  - Tasks on the plan's frontier that share no files run in parallel, at most 4, each in its own
    git worktree, and are merged back one commit per task. Before each batch
    `lib/devkit/resources.py` reads free memory and disk: under 20% the run removes finished
    worktrees and starts nothing new in parallel; under 10% it works one task at a time.
  - Held, never done: deploys, data changes outside a local database, real payments or messages,
    real secrets, push or PR, anything outside the repo. The run builds up to the action, lists
    it with the command to run, and goes on with the work that does not depend on it. Code in
    sensitive areas is built on opus, reviewed by the security auditor and listed in the report
    as built without sign-off.
  - A task that stays red after an opus retry is parked with everything it blocks; the rest goes
    on. `/nxv:auto <brief> <what you did>` resumes from the run log.
  - The harness's tool permission prompts are outside the kit: for a run nobody watches, start
    the session in a mode that does not prompt, in a sandbox or container when you can.
- `/nxv:spec` runs a value check in its first round (`spec-driven-development/references/value-check.md`).
  With a requirement brief, the Objective names the brief goal and function the feature serves,
  and a feature that serves no goal is flagged first: add the goal to the brief, park it, or spec
  it anyway. Without a brief, the Objective states the user's problem, who hits it and when, the
  outcome and the signal that shows it, and what is not done; a request that names only a
  solution ("add an Export button") gets a question about what the user is trying to do, with a
  guess as the recommended answer. Success criteria trace to that outcome or goal. Changes with
  no user-visible behavior skip the check.
- `/nxv:discover`: when the ask names a solution ("a dashboard"), Step 2 asks what goes wrong
  today without it and for whom. Success and each brief goal now name the signal that shows
  them (a number, or what a user can do that they cannot today).
- `/nxv:discover` names the project's domain from the requirement in Step 1 (for example
  "consumer personal finance") and asks you to confirm or correct it; the brief gets a Domain
  line. Next to the builder check, a domain check now reads the draft brief as an analyst who
  has worked in that domain (one per primary domain, at most 2) and lists what the domain needs
  that the brief misses or gets wrong, and which regulation may apply. Regulation points always
  go to Q&A for the customer's legal or compliance contact.
- New command `/nxv:fix-conflict <PR | feature branch> [target]` (skill `nxv:fix-conflict`, run
  only when you type it). It pulls the target and the feature, cuts `fix-conflict/<feature>` from
  the target and merges the feature into it, so the feature branch never receives the target's
  code. Before editing, it shows a plan per conflicted file (what each side changed, the
  resolution: keep both, combine, take one side, regenerate a lockfile or generated file, rename a
  migration) and waits for a yes. After resolving, it checks that no marker is left and that no
  change of either side was dropped, names the files both sides changed that merged without a
  conflict, and runs the project's tests, lint and build. Then it finishes the merge and opens the
  PR with `nxv:create-pr`. A merge with no conflict stops with nothing created.
- `nxv:create-pr` takes `base:<branch>` to open the PR against a branch other than `base_branch`.
- `nxv:improve-skill` writes a case from the input the real session started with. When a source
  says the session began with a link or a bare question and the agent had to fetch the rest, a
  case that pastes the fetched data in (even when the source's own test suggests it) proves
  nothing; a start no case can rebuild (a real PR, network, a device) is reported as "Not
  verified: case cannot reproduce <what>" with the check that can prove it. `/nxv:retro` now
  names that starting input in each proposal's `Test:` line.
- `/nxv:review <PR>` now tells a first review from a re-review. `review-mode.py` reads your
  reviews on the PR and its commits with `gh`: no review of yours gives a full review that does
  not repeat points open threads already raised; commits after your last review give a re-review
  of `SINCE..HEAD` only, one status per comment of yours (`Fixed as asked`, `Fixed differently,
  equivalent`, `Partly`, `Not fixed`) backed by the line at HEAD and a test; no commit since gives
  the list of your open threads. The review opens with a `Mode:` line; `full` forces a full review.
- `nxv:prepare-release-pr`: the PR title now says where the release goes. Direct flow (staging,
  develop): `Release feature.weekly-20261119 to staging`. Release flow: `Release v1.2.2 from
  feature.weekly-20261119`. The PR into production stays `Release v1.2.2`. Before, the first two
  were the branch name reworded (`Feature.weekly 20261119`) and did not show the target.
- New skill `nxv:improve-skill` for maintainers (`/nxv:improve-skill <skill | command> [source]`, not
  invoked by the model). It improves one kit skill or command from a named source: a peer skill on
  GitHub, a `/nxv:retro` report, an upstream triage report or a note. It runs only in a checkout of
  the kit. It first makes sure the target has a dev case with content graders and a held-out case,
  and writes them when missing. Then a baseline with and without the plugin (`claude plugin eval
  --ablation with-without`), up to three rounds of one hypothesis each (delete before reword before
  move before add), and the held-out case at the end. `compare-eval-runs.py` gives the verdict from
  the saved results: a grader that moves by one run is noise, two or more passes gained keeps the
  edit, a tie is kept only when the file got shorter, anything else is reverted. Kept edits are
  staged and never committed; every round goes to `evals/improvement-log.md`. Ideas from
  darwin-skill and skill_forge_zy (see `NOTICE`), both now on the upstream watch list.
- `/nxv:cr` output is shorter. The reply follows a fixed order (In short, Before → after, Impact,
  Size, Sign-off) and states each fact once. It no longer restates fields the user gave, shows only
  the spec lines that change, collapses impact rows with nothing found into one line, and does not
  add behavior the CR did not ask for to the spec wording. A sign-off point is a decision with two
  reasonable answers; what the spec or code already settles is stated, not asked. On the new eval
  `cr-reads-impact-from-code` the reply was about 7,100 characters before and 4,500 to 5,400 over
  three runs after; the eval fails a reply over 6,000.

## 0.5.0 — 2026-12-17

- New skill `nxv:persona-walkthrough` and agent `nxv:persona-user`: a simulated user tries a
  running app and the developers get a report. The user is a persona file
  (`walkthrough.persona_path`, default `docs/personas/{name}.md`) with its own data and goals
  written as wants, never as feature names. The agent knows the app only from the screen: its brief
  holds no spec or code, and it has no search, write or web tools. Three passes: the goals, a sweep
  of the screens left over with odd input, and a cross-check of the spec for features the user
  never found. The persona's "How they behave" lines (how much they read, when they give up, their
  habits) change what the user does on a screen, and the agent stays confused where that person
  would be. Values the user entered are checked wherever the app shows them again. A finding quotes
  the screen and is ranked from three facts: on a goal's path, a way through, every time. Drivers:
  a browser tool for web; for Android a mobile driver tool connected to the session, else `adb`
  (ASCII input only); for iOS a mobile driver tool or `idb`. With none of them the skill says "not
  runnable here" and writes nothing from the code. It
  asks before clearing app data, before a release build or production, and before changing rotation
  or dark mode. The report (`<walkthrough.dir>/<run>/report.md`, default `.walkthrough`, kept out of
  git) counts actions and direct actions per goal, ranks findings Blocker / High / Medium / Nit with
  a screenshot and steps each, and lists what a simulated user cannot judge.
- Replies name tickets, PRs and commits as clickable links. New "Links" rules in
  `references/replies-and-questions.md` and one line in the session writing-rules hook: write
  `[#123](url)` (or `[owner/repo#123](url)` across repos) instead of a bare `#123`, a full URL in
  dialogs and commit footers, and never guess a host. The normalized ref of `issue-tracker` stays
  an internal id. Nothing checks chat yet; the rule alone is in place.
- `/nxv:bug-analyze`: new step 4, "Reproduce on the app", between the spec cross-check and the code
  trace. It runs the Steps to reproduce on the real app: Playwright for web, `adb` or `xcrun simctl`
  for native and WebView, the sample app for an SDK. It ends with reproduced, not reproduced or not
  runnable here, each with its evidence or reason; not reproduced is a sign-off point. It is skipped
  when the spec check shows QA misread a clear spec or finds recorded intent. The old "Reproduce in
  code" is now step 5, "Locate in code", and uses the evidence from step 4. Cross-platform gains a
  "Verified in step 4" item. The command still writes no code.
- `/nxv:bug-analyze` step 1 states the **Bug** and the **Fix goal** in one sentence each, and stops
  to ask when the reading is ambiguous: six named signs (no value in Observed or Expected, a missing
  step or precondition, Observed equal to Expected, several symptoms, a word with two readings, an
  Expected that is a wish). Each question names the reading the command holds, so "yes" confirms it;
  an Expected that is new behavior points to `/nxv:cr`. The closing "In short" opens with the two
  sentences.
- `/nxv:bug-analyze` step 3 handles a missing spec. No file at `spec.path` → look in the ticket, then
  ask for a path or URL; a spec outside the repo is read through a connector or pasted by the user
  and quoted with its link. No spec at all → "no spec" (distinct from "spec silent"), the Expected
  from step 1 is the only source, and the command suggests neither `/nxv:spec` nor a CR; the spec
  deviation step is skipped. With a spec, a deviation still ends in "CR owed" and `/nxv:cr`.
- `/nxv:bug-analyze` step 6 compares fixes. A fixable bug gets at least 3 options when the bug
  allows (at the cause, at the caller or boundary, a guard at the input or UI, config or data), in a
  table with impact range read from the code. The chosen option must meet the Fix goal and remove the
  cause; among those it has the smallest impact range, then the fewest files, then the easiest to
  revert, and each loser gets a line. A bug that cannot be fixed gets a reason written at the level of
  behavior (kind, what blocks it, who unblocks it, workaround) and no options; after sign-off the
  command stops without asking about `/nxv:test` and posts nothing.
- `/nxv:bug-analyze` step 7 checks the dimensions the code branches on or shares (OS, browser engine,
  WebView, breakpoint, layer, each client of an SDK or backend) instead of a fixed platform list. A
  table answers, per platform, whether the bug occurs and whether the chosen fix changes behavior,
  with the basis (`file:line`) and a status: Verified, Inferred or To verify. The To verify list is
  the smallest set that covers each distinct code path, each item with device, steps and expected
  result, and it is passed to `/nxv:test`.
- `/nxv:test` step 2 builds a run list: the bug's own environment first, then each item of the To
  verify list from `/nxv:bug-analyze`. With more than one run it asks once (Run all / Bug's
  environment only / Skip verify) and verifies each on the fixed build with a screenshot named by
  platform. A run that cannot happen here is kept as "not verified" with its reason and the others
  go on; the PR evidence lists those runs. Without a list it behaves as before.

- Writing that reads as machine-made, beyond posted text. New `references/replies-and-questions.md`
  for replies in chat and `AskUserQuestion` dialogs (answer first, no opener or closing recap, a
  dialog that stands alone with descriptions that say what happens next, quoted dialog text shown in
  `language`). A new SessionStart hook (startup, `/clear`, compaction) puts a short form of it into
  every session, so commands and skills do not repeat it; opt out with `writing_rules: false`.
  `grilling-rounds.md` uses `**Q1. <title>**`. The post-text check adds WARN rules for "not X but Y" frames, significance
  claims ("serves as", "plays a key role"), hedges, unnamed sources, a closing summary line,
  decorative emoji and Title Case in headings, and em dashes past a density; Vietnamese and Japanese
  slop words and more -ing riders; and FAILs a curly quote inside code. The check now also runs on
  the requirement brief, the release checklist notes, the release issue and commit messages. The
  code-smell baseline gains Comments (restating, narrating or praising comments). Three evals get a
  `no-chat-filler` grader. Output templates (PR body, PR check comment title, brief, customer
  questions) drop their em dashes.

- `nxv:create-release-issue`: Infra column after FE in the Target list, with the issue's PRs in the
  repos of the new key `release.issue.infra_repos`; a PR not merged is marked, and the collect step
  warns when an issue in the release has one. Infra PRs never decide whether an issue is in the
  release.
- Commands `/nxv:release-pr`, `/nxv:release-review`, `/nxv:release-tag` and `/nxv:release-issue`
  run `prepare-release-pr`, `review-release-pr`, `create-release-tag` and `create-release-issue`.
  The four skills now set `disable-model-invocation: true`: they run only when the user starts
  them, never on a plain request. `prepare-release-pr` reads the `review-release-pr` file for its
  checklist step instead of calling it as a skill. The four evals that checked these skills fire
  on a plain request are removed.
- `nxv:create-release-issue`: create the GitHub issue that runs a Production release instead of
  a release note spreadsheet. Input: the repo to create it in, and a scope issue (its task list)
  or a list of issues. It asks the release date (`YYYY-MM-DD` in the title and body), finds the
  release PRs, puts each issue in or out of the release from their "Included PRs", and creates
  one issue artifact per part: Target list (Migration / data and Client approval boxes), a PR
  checklist per release PR, and Production deploy, Operation finish and Rollback per site, with
  the order taken from the deploy notes. Preview first; a re-run adds only the missing
  artifacts. New keys `release.issue.title`, `release.issue.approval_label`,
  `release.checklists.release_checks`, `release.templates.release_issue`. The BE checklist's Merge Commit
  Review and Sensitive Data items now have an `- OK:` line.
- `/nxv:setup`: create the project's `.claude/nxv-devkit.yml` without hand-copying the sample. It
  reads the repo (remotes, spec / plan / requirement folders, glossary), asks once, shows the
  file and writes it only after a yes, with only the keys that differ from the defaults. Refuses
  to overwrite an existing file without `--force`; never commits.
- Forks: when a remote named `upstream` exists, `base_branch` now defaults to its default branch
  (`upstream/HEAD`, then `upstream/main`, then `upstream/develop`) instead of `origin/HEAD`, so the
  diff scope and merge base follow the repo that receives the PR. New key `pr.repo` names that
  repo; when it is not the repo the branch is pushed to, `nxv:create-pr` runs
  `gh pr create --repo <pr.repo> --head <push-owner>:<branch>`.
- Review: `nxv:code-reviewer` lists, on one `Searched:` line, what it read or searched for every axis
  with no finding, so "no issues" can be checked (`references/orchestration-patterns.md`). The
  `/nxv:review` brief for the opus reviewer is now the diff command, the spec path and a pointer to
  `nxv:code-review-and-quality` instead of a copy of the axes and the format.

- `nxv:create-pr`: the PR flow that lived inside `/nxv:test` is now its own skill, so a plain
  "open a PR" request gets the same body as `/nxv:test` (`references/pr-body-template.md`: Summary
  as the smallest visual, Evidence before / after, Merge Danger, ticket link), the post-text check
  and an English title and body. `/nxv:test` calls it when `pr.skill` is not set. It cannot upload
  screenshots: the body carries a `Screenshot: attach <file>` line per image, and the reply lists
  the files with their full paths for the user to attach.
- `/nxv:model-advice`: check the `model` and `effort` of commands, skills and agents (the kit's
  own or a project's `.claude/` copies) against the rules in `references/model-and-effort.md`, and
  propose fixes in one table. Flags a `model:` on a skill Claude invokes itself (no effect), a
  cheaper model on work whose difficulty changes with no escalation path, and an `effort: medium`
  that repeats the default. Changes only the `model:` / `effort:` lines, after an explicit yes.
- Model choice: every command now sets its own `model:` for the turn that runs it, instead of
  following the session. Opus for `/nxv:plan`, `/nxv:cr`, `/nxv:bug-analyze`, `/nxv:spec`,
  `/nxv:discover` and `/nxv:ship` (a wrong plan, analysis or ship decision spoils everything
  after it); sonnet for `/nxv:build`, `/nxv:test`, `/nxv:review`, `/nxv:code-simplify`,
  `/nxv:webperf`, `/nxv:bug-report`, `/nxv:handoff`, `/nxv:aidd-doc` and `/nxv:retro`. Follow-up
  messages go back to the session model.
- Model escalation: work that is hard moves to a subagent on opus while the rest of the command
  stays on its default, so the cheaper model is no cap. `/nxv:review` and the reviewer in
  `/nxv:ship` use a `nxv:code-reviewer` subagent when the change touches a sensitive area or
  spans about 5 files or more; `/nxv:test` has an opus subagent diagnose a hard bug (read-only,
  its hypotheses feed Prove-It); `/nxv:build` has one implement a task that touches a sensitive
  area or is still red after two attempts. The triggers live in `references/model-escalation.md`.
- Effort: agents set `effort:` next to their `model:` where it differs from the medium default —
  `security-auditor` xhigh; `code-reviewer`, `ui-reviewer` and `web-performance-auditor` high
  (thoroughness, not a stronger model, is what finds more in a review or an audit);
  `code-context-reader` low. `test-engineer` keeps the default.
  Commands set it only where it differs from the models' medium default: `/nxv:plan` xhigh;
  `/nxv:cr`, `/nxv:bug-analyze`, `/nxv:ship` and `/nxv:review` high; `/nxv:bug-report`,
  `/nxv:handoff` and `/nxv:aidd-doc` low. It covers the turn that runs the command, and the
  `CLAUDE_CODE_EFFORT_LEVEL` environment variable overrides it.
- `/nxv:aidd-doc`: generate one document that tells a team how AI-driven development runs in the
  project with this kit — the flow at a glance (Mermaid plus a step table), which command for which
  situation, duties per role (Dev, QA, BA / PM), where the AI stops and what it never does alone,
  one worked example, and the project's own settings from `.claude/nxv-devkit.yml` (including
  layers that skip `/nxv:plan` and `/nxv:build`). Facts are read from the commands and config at
  run time, so the document matches the installed kit version. Writes `docs/aidd-flow.md` (or
  `--output`); an existing file is never replaced without `--force`, and the file is not committed.
- `/nxv:cr`: analyze a change request before any code — checks it is a CR (not a bug, not a
  missing spec), sets each changed spec line against its new wording, lists the impact (code,
  tests that encode the old rule, shared screens, existing data, contracts, plans in progress) and
  sizes it, then stops for sign-off. After the yes it updates the spec in place with a
  `## Change History` row and hands a small CR to `/nxv:test`, a large one to `/nxv:plan`.
  `/nxv:bug-analyze` points to it when a fix needs a CR.
- `/nxv:handoff`: compact the session into a handoff document a fresh agent can pick up, adapted
  from mattpocock/skills' handoff (dated, stale-state warning, suggested skills, references instead
  of copies, system temp dir by default). The draft is piped into `lib/devkit/redaction.py`, which
  replaces tokens, keys, private keys, passwords in `key=value` or URLs, signed URL parameters,
  emails and private IPs with `[REDACTED:<category>]` before anything is written, writes the file
  0600, and refuses an existing target unless `--force` is passed. Sections with nothing
  trustworthy read `Not captured in this session`; a check counts as passed only when its run is in
  the session.
- `/nxv:test after-build`: picks up after `/nxv:build` without writing tests or code again — runs the
  suite once on `HEAD`, then review, verify on Playwright / Simulator against each task's
  acceptance criteria, and a PR over the commits already made. `/nxv:build` now names it as the
  next step.
- `/nxv:test`: whether to review is judged on the diff from the merge base with `base_branch`,
  commits included, so work committed before the step no longer reads as an empty diff and skips
  review.
- `/nxv:plan`: the dependency graph is now a table (Wave | Task | Blocked by | Parallel with) plus a
  one-line critical path, with an optional Mermaid view, instead of an ASCII box-and-arrow drawing
  that broke on plans with many tasks. Detail in the planning skill's `references/dependency-view.md`; the plan
  template gains a `Dependencies` section.
- Grilling rounds: while a lookup subagent runs, wait for its answer and work out the frontier
  again before the next round, instead of asking the questions that do not depend on it (from
  mattpocock/skills 72188b2).
- `project-claude-md` skill: when a project has no CLAUDE.md, propose one — commands, layout and
  conventions read from the repo (unknowns as `TODO(owner):`, no invented commands) plus four
  behavioral guidelines adapted from andrej-karpathy-skills (think before coding, simplicity
  first, surgical changes, goal-driven execution). Shows the draft, writes only after a yes,
  merges into an existing file without dropping lines. Asks the reply and docs languages
  (AskUserQuestion, the project's `language` recommended) and always adds a rule that generated
  text carries no AI trace ("Generated with Claude Code", `Co-Authored-By: Claude`, chat residue),
  backed by an `attribution` block (`commit: ""`, `pr: ""`, `sessionUrl: false`) merged into the
  project's `.claude/settings.json`. Code, comments and commit messages are always English.
  - Existing files: rules go into the file that holds them — `AGENTS.md` when CLAUDE.md only
    imports it (or a new `@AGENTS.md` CLAUDE.md when there is none), the user's pick when both
    `CLAUDE.md` and `.claude/CLAUDE.md` exist.
  - Merge mode shows a coverage table (template item → the existing line that covers it →
    keep / add / add missing points / conflict) and only the added lines; languages the file
    already states are not asked again.
  - A team's own non-empty `attribution` is replaced only after asking; a `settings.local.json`
    override is reported, never edited.
- Post-text check: new FAIL rule `ai-trace` — "Generated with Claude Code", `Co-Authored-By:
  Claude` / Copilot / ChatGPT trailers, `noreply@anthropic.com`, "generated by AI" and the
  Vietnamese and Japanese forms, also inside code blocks. Applies to every PR body, ticket note
  and release note the kit checks.
- First plugin hook (`hooks/hooks.json`, SessionStart on startup): in a git repo with no
  `CLAUDE.md` or `.claude/CLAUDE.md`, adds a note that has Claude suggest the skill once per
  session (with `AGENTS.md` present: a CLAUDE.md that imports it). New config key
  `suggest_claude_md: false` turns it off.
- `/nxv:discover` and the `requirement-discovery` skill: turn a vague customer requirement (RFP,
  emails, meeting notes, a one-line ask) into one requirement brief at `requirements.path`
  (new config key, default `docs/requirements/{slug}/brief.md`), written in `language`.
  - Sizes the request first (already clear → `/nxv:spec`; several projects → split and order).
  - A hypothesis with a confidence, then the why in open questions one at a time, then grilling
    rounds for users, flows, functions (MoSCoW, "done when"), constraints, NFRs, out of scope;
    playback after each block.
  - NFR drafts from a catalog when the customer has no numbers, marked Assumed.
  - Customer-only questions go to the brief's Q&A table (Section, Blocks, Ask, Open → Answered →
    Reflected) written for the customer, and never block the session; `update` folds answers back.
  - A builder check: a fresh subagent plans from the brief alone and lists where it would guess.
- `brainstorm` skill: frame one decision, challenge the framing, 2–4 options including the
  minimal one, one comparison table with verified vs believed points, a pre-mortem, a
  recommendation with what would change it, and an ADR-style decision record.
- `/nxv:spec` reads the requirement brief when one exists; `spec-driven-development` now points
  vague project-level requirements to `requirement-discovery`.
- UI design: `/nxv:discover` asks who makes the design, brand guide or design system and Figma
  links (brief Constraints → Design); `/nxv:spec` asks for each screen's design link and lists
  screens in the Objective. No design yet blocks neither: it goes to Q&A / Open Questions.

## 0.4.0 — 2026-12-04

- Compact subagent reports (ideas from JuliusBrussee/caveman, rewritten):
  - `nxv:code-context-reader`: new `locate` mode — one `path:line — symbol — note` row per site and a
    `Searched:` line, `No match.` when empty; runs on Haiku.
  - `nxv:code-reviewer`: one line per finding (`<ID> path:line: <Severity> <verdict>: <problem>. <fix>.`)
    with a totals line or `No issues.`; one "Done well" line.
  - `references/orchestration-patterns.md` → "Trusting a subagent's report": one targeted check
    before accepting an absence claim, cited `path:line` checked before use; `/nxv:ship` applies it.
  - `references/plain-writing.md` → "When short is not enough": security, one-way changes, ordered
    steps, questions and repeated questions get full sentences; `/nxv:review`, `/nxv:bug-report` and
    the reviewer follow it.
  - `references/commit-message.md`: subject ≤ 50 (hard 72), body only for the why, mandatory for
    breaking changes, security fixes, data migrations and reverts; used by `/nxv:build`, `/nxv:test`
    and `incremental-implementation`.
- Smaller skills, loaded detail on demand (sections moved verbatim into `skills/<name>/references/`,
  each replaced by a pointer that says when to read it):
  - `code-review-and-quality` 455 → 315 lines: change sizing and descriptions, team practice
    (multi-model review, review speed, disagreements), dependency review, the review checklist.
  - `security-and-hardening` 461 → 159 lines: prevention patterns (OWASP, input validation, rate
    limiting), dependency audit triage, AI / LLM security; its review checklist was a subset of
    `references/security-checklist.md` and now points there. The staged-secrets check lists file
    names only (`git diff --cached -G… --name-only`) instead of printing matched lines.
  - `test-driven-development` 410 → 279 lines: writing good tests (a four-line summary stays),
    browser testing with DevTools.
  - `performance-optimization` 350 → 185 lines: the BAD / GOOD code for the common anti-patterns
    (N+1, unbounded fetching, images, re-renders, bundle size, backend caching).
  - `debugging-and-error-recovery` 381 → 289 lines: the non-reproducible-bug tree and test-runner
    commands, the test / build / runtime triage trees, safe fallback examples. The seven triage
    steps, "Red That Was There Before" and the instrumentation rules stay.
  - `code-simplification` 331 → 226 lines: the before / after examples for TypeScript / JavaScript,
    Python and React / JSX.
  - `shipping-and-launch` 309 → 223 lines: feature flag strategy (its four rules stay inline), the
    step-by-step rollout sequence, error reporting code. The pre-launch checklist, rollout
    thresholds, rollback triggers, monitoring list and rollback plan template stay.
  - `prepare-release-pr` 255 → 220 lines: Steps 2 and 3 (judge and confirm the version) move to
    `references/version-bump.md`; their headings stay and tell the release flow to read it, so the
    direct and to-master flows no longer load them.
  - `planning-and-task-breakdown` 265 → 258 lines: the expand → migrate → contract sequence for
    wide refactors (its rule stays inline).
- `tests/plugin`: SKILL.md size caps that only go down (default 200 lines); every
  `${CLAUDE_PLUGIN_ROOT}/…` and skill-local `references/…` path exists; the reviewer and `locate`
  templates match their stated format and totals; plugin hooks have a timeout and a runtime guard.
- README → "Authoring (maintainers)": the rules above, plus measuring a change with a before / after eval.
- `/nxv:retro [focus] [session:<id | path>] [repo:<owner/name>]` (categories adapted from
  mattpocock/skills `retro`): retrospective on how the kit served the current or an earlier session
  (transcripts read filtered, never whole). Traces each signal — user corrections, wrong routing,
  instruction gaps, broken steps, manual work, waste — to the kit text behind it and files it
  under Routing, Automated check (a mechanical mistake gets a script or test, not a prose rule),
  Review placement, Instruction gap, No-op / bloat, Navigation, Tool economy, Information access
  or Broken step; at most 5 proposals by severity (evidence, file and section, change, test,
  confidence). The report holds kit improvements only: no project or personal information, checked
  with the post-text check and a `--ban` list built from the session. Saved to
  `~/.config/nxv-devkit/retro/<YYMMDD-HHmm>.md`; with `repo:` it offers a GitHub issue. Never edits
  the kit; user-invoked only.
- Rules adapted from AI Team Kit (lamngockhuong/aiteamkit, MIT):
  - `code-review-and-quality` / `nxv:code-reviewer`: a deleted-lines pass and a callers pass (search
    named); every finding Confirmed, Plausible (Required at most, with the check that settles it) or
    Refuted on what the code shows, never on "unlikely"; finding IDs (`C1`, `R1`…); re-review after a
    fix limited to the touched files and their callers, two rounds, then hand to the user; a changed
    contract updates its doc or names the stale one; migrations say whether they roll back;
    "Not verified" in the verification story.
  - `/nxv:test`: the review fix is re-reviewed; three ruled-out hypotheses stop the Prove-It loop
    with a handover; a red suite goes on only when the failure is proven red at the merge base
    ("Red That Was There Before" in `debugging-and-error-recovery`, also used by `/nxv:build`).
  - `planning-and-task-breakdown`: Step 6 reads the plan back against the repo (paths, commands,
    consumer counts, names, AC coverage).
  - `/nxv:bug-analyze`: recorded-intent check (tests, `git log -S`, comments, ADRs) before calling
    behavior a bug, and a "Why now" line.
  - `references/plain-writing.md`: "In short" opening and five body rules for readers who were not in
    the session; used by `/nxv:bug-analyze`, `/nxv:bug-report`, `/nxv:review` and `/nxv:ship`.
  - `test-pr-e2e` workspace: `production-host-guard.ts` refuses a site URL whose host has `prod`,
    `prd`, `production` or `live` as a whole part (`E2E_ALLOW_HOST` for an exact exception); no
    wrong-password items on shared accounts. Existing workspaces get the guard only when recreated.

- Post-text check: `skills/issue-tracker/scripts/check-post-text.py <file> [--no-code] [--ban …]`
  fails on template leftovers (`<root cause>`, `$changes`, `{{token}}`, `<!-- … -->`), `TODO` / `TBD`,
  chat residue in English, Vietnamese and Japanese, local paths, banned words and, with `--no-code`,
  any code reference; warns on lead-ins, slop words, -ing riders, exclamation marks and emails.
  Exit 0 / 1 / 2. Run before posting by `nxv:issue-tracker` (every ticket note), `/nxv:bug-report`
  (`--no-code`), `/nxv:test` (PR body), `nxv:test-pr-e2e` (PR comment, tooling words banned) and
  `nxv:create-release-tag` (release notes). Rules in `references/post-text-tells.md`.
- CI: `.github/workflows/tests.yml` runs every test suite on Python 3.9 and 3.12; a new
  `tests/plugin/test_text_encoding.py` fails on a text file that is not UTF-8 or was double-encoded.
- Synced with upstream agent-skills (addyosmani/agent-skills, December 2026):
  - `code-review-and-quality` / `nxv:code-reviewer`: structural checks (a conditional bolted onto
    an unrelated flow, a refactor that only relocates complexity, feature logic in a shared module,
    a file grown past ~1000 lines) with named remedies; findings checked against callers and tests
    before they are reported, base defects labelled apart, zero findings allowed; findings ordered
    by leverage; a mutation (invert one condition, run the suite) to prove the tests catch a
    regression; a clean checkout on the reviewed ref before running tests on a PR; a review
    workflow for dependency upgrades (changelog, one package per change, lockfile diff).
  - `test-driven-development`: discover the repository's own test commands before the first test
    (no default `npm test`); crash and rollback tests exercise the real boundary.
  - `references/security-checklist.md` (OWASP Top 10:2025 numbering, threat modeling, install
    scripts, rate limits in a shared store) and `references/performance-checklist.md` (TTFB
    diagnosis, backend and caching depth) replaced with the upstream versions;
    `security-and-hardening` cites the 2025 numbers.
- Floor guard: `skills/code-review-and-quality/scripts/floor-guard.py [--base <branch>]` reports
  the moves that lower the bar in a change — new suppressions (`@ts-ignore`, `eslint-disable`,
  `rubocop:disable`, `phpcs:ignore`, `# noqa`, …), skipped or focused tests, deleted test files,
  assertions removed from a test file that stayed, unfinished work (`TODO`, empty `catch`, stubs).
  Locations only, never the line text; exit 0 / 1 / 2. `/nxv:review` and `nxv:code-reviewer` run it.
- `nxv:review-release-pr`: new item **Quality Floor** in both default checklists (FE 7 items,
  BE 15) fed by a new `floor` field of `collect-review-context.py`. A project with its own
  checklist file keeps it unchanged; add the item there to use the field.
- `evals/`: trigger cases for `claude plugin eval` on the skills that are easy to confuse
  (code review vs release checklist, bug-analyze vs TDD / `/nxv:test`, test-pr-e2e vs `/nxv:test`,
  prepare-release-pr vs create-release-tag, bug-report vs bug-analyze). Run on demand:
  `claude plugin eval . --no-publish` (real model calls; results in the ignored `evals/results/`).

- `nxv:test-pr-e2e` can audit the pages a PR changes for layout and accessibility
  (`pnpm ui-audit <site> <path…>` in the Playwright workspace): full-page screenshots at 360 / 768 /
  1024 / 1440 / 1920 px, a Tab pass (invisible focus, focus hidden under a sticky bar, keyboard
  trap), a reduced-motion pass, and checks for sideways scroll, missing alt / labels / names, tap
  targets under 24 px, contrast, blocked zoom, console errors and failed requests. Proposed in the
  plan, confirmed on screenshots, and reported in the PR comment as observations. Screenshots go to
  `evidence/`, the report to the unshared `ui-audit-output/`. Existing workspaces get it from the
  template (`init-e2e-workspace.py` keeps existing files, so copy `ui-audit/`,
  `scripts/ui-audit.sh` and the `ui-audit` script by hand).
- New agent `nxv:ui-reviewer`: seven-phase UI review (interaction, responsive, polish, WCAG 2.2 AA,
  robustness, console), every finding backed by a screenshot or a measured value, split into
  "from this PR" and "already there".
- `references/accessibility-checklist.md` moves to WCAG 2.2 AA (focus not obscured, dragging
  alternatives, 24 px targets, consistent help, redundant entry, accessible authentication), plus
  reflow, zoom, dark mode, motion and form error handling; its dangling reference to a
  `frontend-ui-engineering` skill is gone.
- Adapted from nextlevelbuilder/ui-ux-pro-max-skill (MIT); attribution in `NOTICE`.

- `/nxv:spec`, `spec-driven-development` and `/nxv:bug-analyze` ask in grilling rounds
  (`references/grilling-rounds.md`): numbered questions, each with a recommended answer, facts
  looked up instead of asked, until no open decision remains.
- `debugging-and-error-recovery`: no theory before one command goes red on the bug; minimize
  until every element is load-bearing; 3–5 ranked falsifiable hypotheses shown to the user;
  `[DEBUG-xxxx]`-tagged temporary logs; a missing correct test seam is reported as a finding;
  the regression test (Step 5) now comes before the fix (Step 6), and a bug with no red loop
  ends in asking the user, never in a fix on a theory.
  `/nxv:bug-analyze` lists ranked hypotheses when it cannot pin one line, and `/nxv:test`
  confirms the top one with the red test.
- The red test of a bug asserts the Expected behavior and fails with exactly the Observed
  symptom (it no longer reads as asserting the symptom itself); `/nxv:test` builds a new feature
  one test → one implementation at a time.
- `/nxv:test` PR body follows `references/pr-body-template.md`: Summary as the smallest visual,
  Evidence before / after (the red test output is kept for "before"), Merge Danger (one-way or
  two-way door, blast radius).
- `/nxv:review` adds a Spec axis, run by a fresh-context subagent against the ticket or spec and
  reported under its own heading, and a Fowler code-smell baseline (`references/code-smell-baseline.md`).
  Without an Agent tool the reviewer does the Spec pass itself; the `nxv:code-reviewer` persona in
  `/nxv:ship` now runs it too and reports `Spec: no spec found` instead of asking.
- `planning-and-task-breakdown`: tasks list "Blocked by", the frontier of unblocked tasks can run
  in parallel, and wide refactors are sequenced expand → migrate → contract.
- `test-driven-development`: agree the test seams before the first test (seams from
  `/nxv:bug-analyze` or the plan `/nxv:build` works through need no second confirmation); new anti-patterns
  "tautological assertion" and "horizontal test batches".
- Adapted from mattpocock/skills (MIT); attribution in `NOTICE`.
- Fix `test-pr-e2e` description: an unquoted `#` cut it short in YAML, dropping the trigger
  phrases after `"check PR` and the "Not for API-only PRs" boundary.
- Shorter descriptions for `prepare-release-pr`, `review-release-pr`, `create-release-tag` and
  `test-pr-e2e`, within the 1024-character Agent Skills limit; details stay in each SKILL.md.
- New `tests/plugin/`: every frontmatter parses to the text it shows, skill descriptions stay
  within the Agent Skills limits, and nothing under `skills/` contains Japanese.
- Skills are English-only: Japanese trigger phrases removed from the descriptions, the
  `review-release-pr` checklist heading is now `## Pre-release checklist (FE|BE)`, and the
  `test-pr-e2e` comment example uses English UI labels.
- `test-pr-e2e` no longer reads Japanese PR section headings; only `Not checked` / `How I checked` / `What to check` are recognised. On a PR without them the
  check steps come from the diff.

## 0.3.0 — 2026-12-03

- New skill `test-pr-e2e`: checks a frontend PR in a real browser with video and screenshot
  evidence per item, plans from the PR's own check sections, drafts the English PR comment.
- When a project has no Playwright workspace, the skill offers to create one from the bundled
  `workspace-template/` (kept local through `.git/info/exclude`); `--refresh` rewrites its site data.
- New `e2e:` section of `.claude/nxv-devkit.yml`; `verify.playwright_dir` is the workspace.
- Config reading shared by every skill moved to `lib/devkit/`; inside a submodule without its own
  config, the superproject's config is used.

## 0.2.0 — 2026-12-03

- New skills `prepare-release-pr`, `review-release-pr`, `create-release-tag`: release PRs with a
  version proposal, the FE / BE pre-release checklist, and the tag + GitHub release after the merge.
- New `release:` section of `.claude/nxv-devkit.yml` (schema: `references/config-schema.md`):
  targets, branch names, tag prefix, checklists, PR body and release notes templates, team
  process notes. Without it, the project's own GitHub repo is the single target.
- Shared Python code of these skills in `lib/release/`, unit tests in `tests/release/`.

## 0.1.0 — 2026-11-11

- First release: 10 commands under the `/nxv:` namespace, 12 skills, 5 agents.
- All project-specific values moved to the consuming project's `.claude/nxv-devkit.yml`
  (schema: `references/config-schema.md`).
- New `issue-tracker` skill: identify / read / comment on GitHub issues and Redmine tickets
  (bundled `redmine.sh`, credentials from env or `~/.config/nxv-devkit/redmine.env`).
- `code-context-reader` rewritten stack-agnostic: layers come from the config or are inferred
  from manifests.
- `/nxv:test` opens PRs through `pr.skill` when configured, else a generic `gh pr create` flow.
