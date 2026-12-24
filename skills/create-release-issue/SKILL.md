---
name: create-release-issue
description: Create the GitHub issue that runs a Production release - title "[OPERATION] Release YYYY-MM-DD" (release.issue.title), a short body, and one issue Artifact per part (Target list with Migration / data and Client approval boxes, a PR checklist per release PR, Production deploy, Operation finish and Rollback per site), so the team ticks each step on the issue itself. Takes the repo to create the issue in and either one scope issue whose task list names the release items or a list of issues; asks the release date, shows a preview, creates nothing before a yes. Use whenever the user wants a release issue, release note issue, release checklist issue or operation issue for a release, e.g. "create the release issue", "make the release note for this release", "release checklist issue from the scope issue" - even if they never say "skill". Not for release PRs (prepare-release-pr), the pre-release review (review-release-pr) or tags (create-release-tag).
argument-hint: "<repo-url> <scope-issue-url | issue urls...> [--issue N]"
disable-model-invocation: true
---

# Create release issue

A release issue replaces the release note spreadsheet. Its body stays short; each part of the
work is an issue Artifact (the "Add artifact" panel), so the team ticks boxes artifact by
artifact. Assignees, labels, type, fields and projects stay empty: the user fills them in.

Everything goes through `gh`; nothing is written to GitHub before the user says yes to the preview.

**Two rounds.** When no repo has an open release PR yet (nothing merged toward production), the
issue is made in two rounds. Round 1 creates it with the Target list only: every PR written in
the scope is planned, an issue with no PR yet is listed apart under "Planned, no PR yet" (no box
to tick), and the body's release PR table says `pending`. Round 2 runs once the
release PRs are open: the same steps with `--issue N --refresh` add the PR checklists, deploy,
finish and rollback, rewrite the Target list from "Included PRs" and fill the body's table. When
only some repos have a release PR, there is one round, as before: the other repos' PRs count as
not in the release (step 1 warns).

## Project settings

Load the project config (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`, section `release`):

- `release.targets` with `side` (`fe` / `be`): a site is an FE target with the BE targets of its
  product (`<product>-<site>` keys); a BE no FE pairs with is a site of its own;
- `production_branch`, `release_branch`, `head_prefix`, `long_lived`: which PRs are release PRs,
  which only carry other PRs, and where production is back-merged;
- `release.issue.title` (default `[OPERATION] Release $date`), `release.issue.approval_label`
  (default `Client approval`), `release.issue.infra_repos` (repos whose PRs fill the Infra column);
- `release.checklists.fe` / `.be` (pre-release checklist) and `.release_checks` (release checks),
  `release.templates.release_issue` (body);
- `release.process_notes`: the team's rules; where it differs from this file, it wins;
- `language`: talk to the user in it. Write the issue in English unless the user asks for
  another language; then translate the rendered files before step 5, keeping every link, ref and
  checkbox as it is.

Scripts: `S=${CLAUDE_PLUGIN_ROOT}/skills/create-release-issue/scripts` (Python 3.9, stdlib only).

## Input

The first two are required. Missing one: ask for it in one short question; never guess a repo.

| # | Input | Accepted forms |
|---|---|---|
| 1 | Repo to create the issue in | `https://github.com/owner/repo` or `owner/repo` |
| 2 | What is in the release | One scope issue (its `- [ ]` items, with the PRs written next to each, are the release), or several issue URLs / `owner/repo#n` (the issues themselves) |
| 3 | Optional: `--issue N` | The issue already made (round 2, or a later re-run); step 1 takes `--issue N`, step 5 `--issue N --refresh` |

The release date is not an argument: it is asked in step 3.

## Step 1 — Collect

```bash
python3 $S/collect-release-issue-context.py --repo <repo> [--issue N] <scope-or-issues...>
```

With `--issue N`, always pass it here too: the release PRs in that issue's table are used in any state,
so a re-run after they are merged still finds them.

It writes `context.json` into `out` (default `<tmp>/nxv-release-issue/<owner>__<repo>/`; the
`out` of the summary is the `<out>` of the next steps) and prints a summary: rows in and not in the release, the release PR of
each repo (the table of issue N first, then scope mentions, else the open release PR), the sites, date candidates and
warnings. Rules it applies: only task-list items of the scope count, and a bare `#n` inside a `(...)`
note of an item is not a reference (it names a PR of the item's own repo); an issue is in the release
when one of its PRs (written with it in the scope, or cross-referencing it) is under "Included
PRs" of a release PR. The Issue column comes from the PR: the issue on the `Refs` line of its body
(`Refs #17`, `Refs: <url>`; inside a sentence only `Refs owner/repo#n` or a URL), else it says `Not found`; the row's boxes then name the scope issue or the
PR. The Story column lists that issue's sub-issues whose title starts with `[Story]` (any case), else
the `[Story]` issues of the release issue's repo whose title names it (`app#17`), else `Not found`.
An issue whose PRs are all in `infra_repos` is not in the release: it gets one box under "Infra only". Issues given directly instead of a scope issue are shown as given.

Show the warnings; each needs the user's word before you go on:

- a repo neither in `release.targets` nor in `release.issue.infra_repos`, readable or not: ask whether
  it is an infra repo and whether to list its PRs. Yes: add it to `infra_repos` and collect again; a
  repo this gh login cannot read needs access first, else its PRs stay out of the issue;
- a release PR merged since the issue was made, with none in its table: ask whether it is this
  release; yes: collect again with `--release-pr <ref>` (one per repo). Never go on as round 1;
- a release repo not in `release.targets` (no side): it must be added to the config with its
  `side`; the renderer refuses it;
- no release PR is open yet (`planned: true` in the summary): say this is round 1 and what round 2
  adds, then go on, or wait for the release PRs;
- issues of the scope with no PR yet: in round 1 they are "Planned, no PR yet"; in round 2 they
  are not in this release, so ask whether to move them to a later release or wait for their PRs;
- a release PR that is merged or closed, or a repo with PRs in scope but no release PR: point to
  the right release PR, or carry on knowingly;
- a release PR without a deploy or rollback section, task items with no reference, an issue in
  the release with a PR still open outside it (the Target list flags it too), or an infra PR not
  merged;
- an issue of the scope whose PRs name another issue on their `Refs` line: the list shows the issue
  from `Refs`, so confirm it is the right one or have the PR body fixed;
- rows whose Issue is `Not found`: go on, or add the `Refs` line to the PR body and collect again;
- a checked `- [x]` task item: it still counts, so confirm it is in this release or remove its
  row from `context.json`;
- the issue repo is public and the sources are private: the issue copies their titles and deploy
  notes, so ask before going on.

## Step 2 — Write the deploy plan

Round 1 (`planned`): skip this step; there are no deploy notes yet.

Read `${CLAUDE_PLUGIN_ROOT}/skills/create-release-issue/references/deploy-plan.md`, then write
`deploy-plan.json` next to `context.json`, from the `deploy` and `rollback` text of each release
PR in `context.json`. Every order and extra step comes from those notes, with its source; when
the notes give no order, say so in the plan. Never invent one.

## Step 3 — Ask the release date

One AskUserQuestion. The question stands alone: "Release date for the issue <title template>
(YYYY-MM-DD)? Type another date in Other." Options: up to three `date_candidates` (the first one
`(Recommended)`, each with where it came from: scope title, milestone, scope body); with fewer
than two, add today and the next day in `release.timezone`. The user may type the date in Other.

Pass the answer to step 4 as it is: the script accepts `2026-12-10`, `20261210` and
`2026/12/10`, writes `YYYY-MM-DD`, and refuses a date that does not exist; then ask again.

## Step 4 — Render and preview

```bash
python3 $S/render-release-issue.py --context <out>/context.json --plan <out>/deploy-plan.json --date <date>
```

In round 1, leave out `--plan`. It writes `issue-body.md`, `artifacts/NN.md` and `manifest.json`, or exits 1 with the reasons
(a plan that does not fit the sites, a bare `#n`, an artifact name GitHub refuses: only letters,
digits, spaces, `.`, `-`, `_`). Fix the plan and run it again. Then check `issue-body.md` and each
`artifacts/NN.md` with `python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <file>`: fix every FAIL, and reword a WARN
only in text you wrote into the plan; a PR title or deploy note is quoted as written.

Then one AskUserQuestion: target repo, title, the counts (in / not in the release, release PRs,
infra only, sites) and every order taken as "no order written"; in round 1, say the issue gets the Target
list only and round 2 adds the rest. In round 2 the options say "Update issue #N". Put the Target list artifact in the option
`preview`. Options: `Create the issue (Recommended)`, `Change something`, `Cancel`. A change: edit
the plan (or the rendered file for wording) and render again.

## Step 5 — Create

```bash
python3 $S/create-release-issue.py --manifest <out>/manifest.json
```

It creates the issue (title and body only), then the artifacts one by one (a 429 is retried),
then turns the body's artifact list into links. On a failure halfway it prints what was created
and the `--issue N` command that adds only what is missing and links the body: run it. The same
`--issue N` adds a part to an issue that already exists; an artifact already there is never
rewritten, since people may have ticked it, and a body someone edited is left as it is. An open
issue with the same title stops the run: offer `--issue N`, or `--new` for a second issue.
`--dry-run` shows what it would do.

Round 2: `--issue N --refresh`, with N the round-1 issue. Run `--dry-run` first and show its
`would_refresh` and `not_refreshed` in the preview. An artifact whose text changed is rewritten
(GitHub keeps the old version) and its ticked boxes are ticked again by their text. One whose
ticked box has no line in the new text is left as it is and listed in `not_refreshed`: tell
the user which box, so they move the tick by hand. In the body, the `pending` rows become the
release PRs and the new artifacts are listed; the lines people filled in (window, owner) stay.

## Step 6 — Report

```
Issue: https://github.com/acme/ops/issues/42 — [OPERATION] Release 2026-12-10
| Artifact | Boxes |
|---|---|
| 1. Target list | 34 |
| 2.1 PR checklist - shop-api - BE | 19 |
| ... | ... |
Not in this release: 4 issues (listed in the Target list).
```

Then one line: assignees, labels, type and projects are left for the user, and the release
window and owner in the body are filled by hand. After round 1, add when to run round 2: once
every release PR is open, `/nxv:release-issue` again with `--issue N`.
