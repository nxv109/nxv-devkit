# nxv-devkit

Claude Code plugin with a spec → plan → build → test → review → ship workflow, plus QA bug
analysis and fix reports. All project-specific values (paths, trackers, language, special
layers) live in one config file in the project that uses it — the plugin holds none.

Marketplace: `nxv-devkit` · plugin: `nxv` · commands: `/nxv:<command>`.

## Origins

This plugin is not an original creation of its maintainer. It is a curated collection: most of
it is adapted from open-source skill sets written by other people, then reshaped by what worked
(and what didn't) on real client projects — release flows, QA bug handling, PR checks on staging.
The maintainer's own part is mainly the glue: the project config file, the tracker integration,
the QA bug commands and the release / e2e scripts.

Main sources (all MIT, credited file by file in [NOTICE](NOTICE)):

- [addyosmani/agent-skills](https://github.com/addyosmani/agent-skills) — the spec → plan → build →
  test → review → ship workflow, most bundled skills, agents and checklists
- [mattpocock/skills](https://github.com/mattpocock/skills) — grilling rounds, debugging loop,
  Spec review axis, PR body template, code-smell baseline, handoff document
- [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) —
  UI review phases, layout and accessibility audit, WCAG 2.2 items
- [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) — copy tells (chat residue, slop
  words, riders) narrowed into the post-text check, and the UTF-8 double-encoding test
- [forrestchang/andrej-karpathy-skills](https://github.com/forrestchang/andrej-karpathy-skills) —
  a few coding-guideline lines (scope test, cleanup of own orphans, match existing style) and the
  four behavioral guidelines in the `project-claude-md` template
- [obra/superpowers](https://github.com/obra/superpowers) — open why questions before options,
  playback in parts, sizing the request, the builder check on the requirement brief
- [lamngockhuong/aiteamkit](https://github.com/lamngockhuong/aiteamkit) — review verdicts and
  re-review ceiling, plan read-back, pre-existing red at the merge base, plain-writing rules,
  production-host guard for e2e

Project-specific names and data were removed before publishing; the practices kept are the ones
that held up in day-to-day use.

## Commands

| Command | What it does |
|---------|--------------|
| `/nxv:discover` | Turn a vague customer requirement into an agreed requirement brief (goals, users, function list, NFRs, out of scope, Q&A for the customer); `update` folds the customer's answers back in |
| `/nxv:spec` | Write a structured spec before code, starting from the user's problem or the brief goal the feature serves (reads the requirement brief when there is one) |
| `/nxv:plan` | Break the spec into small, verifiable tasks |
| `/nxv:build` · `/nxv:build auto` | Implement the next task (or the whole plan) test-first, one commit per task |
| `/nxv:auto` | Unattended run of a requirement brief or PRD to a built app on a branch, with no question on the way: spec per function, one plan, build, review and test. Open points are decided the way a practitioner of that field would and logged in `auto-run.md` beside the brief; tasks that share no files run in parallel, each in its own worktree, with fewer at a time when free memory or disk drops under 20%. Deploys, destructive data changes, real payments, real secrets and push or PR are never done: they are held for you with the command to run. The other commands keep their stops |
| `/nxv:test` · `/nxv:test after-build` | TDD / Prove-It loop, then review → verify on Playwright / Simulator → PR → fix report; `after-build` skips the loop for work `/nxv:build` already committed |
| `/nxv:review` | Five-axis code review, plus a Spec axis against the ticket or spec |
| `/nxv:code-simplify` | Simplify recent changes without changing behavior |
| `/nxv:ship` | Parallel review by three personas → go / no-go with a rollback plan |
| `/nxv:webperf` | Web performance audit |
| `/nxv:bug-analyze` | Analyze a QA bug (scope, spec cross-check, reproduce on the app, fix proposal) — no code |
| `/nxv:bug-report` | Write the QA fix report and post it to the ticket |
| `/nxv:cr` | Analyze a change request against the spec (before → after, impact on code, tests and data, size) — no code; after sign-off it updates the spec and hands over to `/nxv:test` or `/nxv:plan` |
| `/nxv:ux-improve` | Look again at a finished feature or screen after using it: reads its docs and code, then answers what problem it solves, how well the current UI/UX solves it, whether a better way exists and whether the trade-off is worth it. Verdict: change, small fix only, or keep. No code; after sign-off it hands over to `/nxv:cr`, `/nxv:test` or `/nxv:spec` |
| `/nxv:handoff` | Compact the session into a handoff document for a fresh agent (system temp dir by default); a script redacts secrets and personal data before writing and refuses to overwrite an existing file without `--force`; gaps read `Not captured in this session` instead of a guess |
| `/nxv:aidd-doc` | Generate a team-readable AIDD flow document (`docs/aidd-flow.md` by default) from the kit's commands and the project's config: main flow, bug flow, change-request flow, where each role signs off; reads the facts at run time and refuses to overwrite an existing file without `--force` |
| `/nxv:retro` | Retrospective on how the kit served a session (current or `session:<id>`) → up to 5 kit improvement proposals; the report holds no project or personal information (saved in `~/.config/nxv-devkit/retro/`, optional issue with `repo:<owner/name>`) |
| `/nxv:improve-skill` | Maintainers, in a checkout of the kit: improve one skill or command from a named source (a peer skill on GitHub, a `/nxv:retro` report, an upstream triage report, a note) and keep only the edits that `claude plugin eval` runs prove. Baseline with and without the plugin, one hypothesis per round, a script gives keep or revert from the grader results (a tie is kept only when the file got shorter), a held-out case at the end; kept edits are staged, never committed |
| `/nxv:model-advice` | Check the `model` and `effort` of commands, skills and agents against `references/model-and-effort.md` and propose fixes; flags a `model:` that has no effect and cheap-model work with no escalation path; edits frontmatter only after a yes |
| `/nxv:setup` | Create the project's `.claude/nxv-devkit.yml`: reads the repo for the values it can (base branch, tracker, spec and plan folders, glossary), asks once, shows the file, writes it only after a yes and only with keys that differ from the defaults; refuses to overwrite without `--force` |
| `/nxv:fix-conflict` | Resolve a PR's merge conflicts on a `fix-conflict/<feature>` branch cut from the target, so the feature branch never receives the target's code: pull both branches, merge, show a plan per conflicted file and wait for a yes, resolve, check nothing from either side was lost, run tests, lint and build, finish the merge, then open the PR with `nxv:create-pr` |
| `/nxv:release-pr` | Open the release PRs (runs `nxv:prepare-release-pr`) |
| `/nxv:release-review` | Run the FE / BE pre-release checklist on release PRs, then ask where the result goes: release issue, PR body or nowhere (runs `nxv:review-release-pr`) |
| `/nxv:release-tag` | Tag and publish the GitHub release after the merge into production (runs `nxv:create-release-tag`) |
| `/nxv:release-issue` | Create the issue that runs a Production release (runs `nxv:create-release-issue`) |

Bundled skills (`nxv:<name>`): `requirement-discovery`, `brainstorm` (compare options, recommend,
record the decision), `spec-driven-development`, `planning-and-task-breakdown`,
`incremental-implementation`, `test-driven-development`, `debugging-and-error-recovery`,
`doubt-driven-development`, `code-simplification`, `code-review-and-quality`,
`security-and-hardening`, `performance-optimization`, `shipping-and-launch`, `issue-tracker`,
`project-claude-md` (draft a CLAUDE.md from the repo plus behavioral coding guidelines; a
SessionStart hook suggests it once when the project has none — opt out with
`suggest_claude_md: false`).
A second SessionStart hook (on startup, `/clear` and compaction) puts the short writing rules for
replies and `AskUserQuestion` dialogs into every session, so no command has to repeat them; opt out
with `writing_rules: false`.

Release and PR-check skills (driven by the `release:` and `e2e:` sections of the project config;
they need Python 3 and `gh`, plus PyYAML or `ruby` to read the YAML; `test-pr-e2e` also needs
Node ≥ 20.12 and pnpm):

The four release skills run only when you start them (`/nxv:release-*` above, or the skill's own
`/nxv:<skill>`); Claude never starts them on its own, since each one writes to GitHub.

| Skill | What it does |
|-------|--------------|
| `nxv:prepare-release-pr` | Opens the release PRs: head → staging / develop, head → a new `release_vX.Y.Z` cut from production (version proposed from the diff), release branch → production |
| `nxv:review-release-pr` | Runs the FE / BE pre-release checklist on production...head and writes the result into the release issue or the PR, as the user chooses |
| `nxv:create-release-tag` | Creates the tag and GitHub release after the merge into production, notes from a template |
| `nxv:create-release-issue` | Creates the issue that runs a Production release from a scope issue or a list of issues: asks the release date, then one artifact per part (Target list with Migration / data and Client approval boxes, a PR checklist per release PR, deploy, finish and rollback per site) |
| `nxv:create-pr` | Opens a pull request for the current change (branch, commit, push, body from the PR template with Summary, Evidence, Merge Danger and the ticket); screenshots are attached by the user |

| `nxv:test-pr-e2e` | Checks a frontend PR in a real browser (staging or a local build of its head), records a video and a screenshot per item, optionally audits the changed pages for layout and accessibility at five widths (`pnpm ui-audit`), and drafts the PR comment; creates the local Playwright workspace from a template when the project has none (`e2e:` section) |
| `nxv:persona-walkthrough` | Tries a running app the way a user would and reports to the developers: a simulated user (a persona file with its own data and goals, kept away from code and specs) works through the goals in a browser, on an Android device or emulator (a mobile driver tool or `adb`) or on an iOS simulator, then the remaining screens are swept and the spec is cross-checked for features the user never found. The report counts actions per goal and ranks findings, each with a screenshot and steps; asks before clearing app data or touching a release build (`walkthrough:` keys) |

Tests of their scripts: `python3 -m unittest discover -s tests/release` and `-s tests/e2e`;
frontmatter of every skill, agent and command, English-only `skills/`, clean UTF-8 in every text
file, SKILL.md size caps, file paths the prose points at, the agents' output templates and hook
guards: `-s tests/plugin`. Post-text check: `-s tests/text`. CI (`.github/workflows/tests.yml`) runs
every suite on Python 3.9 and 3.12.
Floor guard: `-s tests/review`. Upstream watch (maintainer tooling in `.github/upstream/`: weekly
scan of the source repos into an `upstream-watch` issue, local read-only triage with
`triage-upstream-changes.sh`): `-s tests/upstream`. Skill routing (real model calls, on demand):
`claude plugin eval . --no-publish`, one case: `--case <name> --runs 1 --ablation none`.
Bundled agents: `nxv:code-context-reader`, `nxv:code-reviewer`, `nxv:security-auditor`,
`nxv:test-engineer`, `nxv:web-performance-auditor`, `nxv:ui-reviewer` (seven-phase UI review, WCAG 2.2 AA,
evidence from screenshots), `nxv:persona-user` (the simulated user of `nxv:persona-walkthrough`; no
search, write or web tools).

## Install

```bash
# private repo: Claude Code clones with your git credentials and never prompts
gh auth login && gh auth setup-git

claude plugin marketplace add <org>/nxv-devkit
claude plugin install nxv@nxv-devkit --scope project   # or --scope user for every project
```

Inside a session: `/plugin marketplace add <org>/nxv-devkit`, then `/plugin install nxv@nxv-devkit`.
Try a local checkout without installing: `claude --plugin-dir ./nxv-devkit`.

### Make it known to the whole team

Commit this to the project's `.claude/settings.json`. Each teammate still runs the
`claude plugin install … --scope project` line above once.

```json
{
  "extraKnownMarketplaces": {
    "nxv-devkit": { "source": { "source": "github", "repo": "<org>/nxv-devkit" } }
  },
  "enabledPlugins": { "nxv@nxv-devkit": true }
}
```

## Configure a project

Run `/nxv:setup` in the project, or copy the sample by hand:

```bash
cp <path to nxv-devkit>/templates/nxv-devkit.example.yml .claude/nxv-devkit.yml
```

Every key is optional; schema and defaults: [references/config-schema.md](references/config-schema.md).
Without the file the plugin uses generic defaults (specs in `docs/specs/`, GitHub issues, `gh pr create`).

### Redmine credentials

Only needed for `trackers.default: redmine`. Never put them in the config or the repo:

```bash
mkdir -p ~/.config/nxv-devkit
printf 'REDMINE_URL=%s\nREDMINE_API_KEY=%s\n' 'https://redmine.example.com' '<your key>' > ~/.config/nxv-devkit/redmine.env
chmod 600 ~/.config/nxv-devkit/redmine.env
```

Env vars `REDMINE_URL` / `REDMINE_API_KEY` override the file. A project with its own Redmine
CLI can point `trackers.redmine.cli` at it (interface: `show <id>`, `note <id> <file>`).

## Update

```bash
claude plugin marketplace update nxv-devkit
claude plugin update nxv@nxv-devkit
```

Changes apply after `/reload-plugins` or a new session.

## Authoring (maintainers)

- **SKILL.md is loaded whole every time the skill fires.** Keep it to the workflow, its gates and
  one-line pointers; worked examples, checklists and rarely needed sections go to
  `skills/<name>/references/`, each pointer saying when to read it. Default cap 200 lines; the
  skills already over it have their own cap in `tests/plugin/test_skill_size.py`, which may only go down.
- **A subagent's report is pasted into the caller's context.** Give it a fixed compact shape (one
  row or finding per line, a totals line, an explicit empty result) and keep its template matching
  that shape — `tests/plugin/test_agent_output_formats.py` checks the two bundled ones.
- **A prompt's style becomes the output's style.** Write templates, examples and quoted dialogs the
  way the output should read: sentence-case headings, a colon or comma where an em dash would go,
  bold only where it matters. Rules for what the user reads: `references/replies-and-questions.md`
  (chat and `AskUserQuestion`, summed up by `hooks/session-writing-rules.sh`; change both together)
  and `references/post-text-tells.md` (posted text, with its checker).
- **A hook must never break a session.** Set a `timeout`, start with
  `command -v <runtime> >/dev/null 2>&1 || exit 0;`, and on error print one line to stderr and exit
  0 — no stack trace. `tests/plugin/test_hook_commands.py` checks the first two.
- **Measure before claiming a saving.** Run the same eval case before and after
  (`claude plugin eval . --no-publish --ablation none --runs 3 --case <name>`) and compare cost per run.
- **Prove a skill edit with runs, not by reading it.** `/nxv:improve-skill <skill | command> [source]` runs the
  target's eval cases before and after each edit and reverts what the graders do not back
  (`skills/improve-skill/scripts/compare-eval-runs.py`, tested in `tests/plugin`). Rounds are logged in
  `evals/improvement-log.md`, reverted ones too, so a failed idea is not tried twice.

## Release (maintainers)

1. Bump `version` in `.claude-plugin/plugin.json` — installs only see a new release when it changes.
2. Add a `CHANGELOG.md` entry.
3. `claude plugin validate . --strict` must pass.
4. Identifier scan: `grep -rniE -f ~/.config/nxv-devkit/denylist.txt --exclude-dir=.git --exclude-dir=results .` must print nothing.
   The denylist holds names of the projects this kit came from; it lives **outside** this repo on purpose.
5. Commit, tag `v<version>`, push. CI (`secret-scan`) runs gitleaks over the full history.

## Not bundled

Some bundled skills mention other `agent-skills` skills for further reading
(`git-workflow-and-versioning`, `browser-testing-with-devtools`, `source-driven-development`,
`context-engineering`). They are not part of this plugin; install upstream `agent-skills` if you want them.

## License

Derived in large part from third-party MIT-licensed work (see [Origins](#origins)). Which file
comes from which source, and what was changed, is listed in [NOTICE](NOTICE); full license texts
are in [third_party_licenses/](third_party_licenses/).
