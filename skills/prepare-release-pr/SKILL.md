---
name: prepare-release-pr
description: Prepare the release PRs of a project's repos (one repo, or the targets under `release:` in .claude/nxv-devkit.yml). Arguments in order - base branch (optional), head branch (the branch to release), targets. No base - propose MAJOR / MINOR / PATCH from the diff against production, confirm per repo, cut release_vX.Y.Z from production and open head → release branch. With a base (staging, develop) - open head → base, no version step. Head is a release branch or `release` - open release branch → production. Each PR carries the release checklist. Use whenever the user wants to prepare, cut or open a release branch or release PR, or the weekly branch PR into staging or develop, e.g. "open the release PR", "prepare the release", "cut release_v", "open the weekly PR into staging", "open release_v into master", "release PR to master", "release api", "release all" — even if they never say "skill". Not for a go / no-go review (shipping-and-launch) or tagging after the merge (nxv:create-release-tag).
argument-hint: "[base_branch] [head_branch | release] [targets]"
disable-model-invocation: true
---

# Prepare release PR

A release goes out in up to three PRs from the branch to release (the **head branch**):

- **Direct flow** (base branch given, e.g. `staging`, `develop`): open `<head> → <base>`, for
  example to check the release on staging. No version, no new branch.
- **Release flow** (no base branch): pick the version, cut the release branch from production,
  open `<head> → <release branch>`.
- **To-master flow** (head is a release branch, or `release`): once `<head> → <release branch>`
  is merged, open `<release branch> → <production>`, the PR whose approval is the production
  sign-off. No version step: the branch name carries it.

Every PR this skill opens carries the pre-release checklist of `nxv:review-release-pr` (FE for
frontend targets, BE for APIs), run on `<production>...<head>` just before the PR is created,
inside one PR body template. The skill never edits the body of a PR that already exists; that is
review-release-pr's Step 4, and only with the user's go-ahead.

Everything runs through `gh` against GitHub, never a local checkout (local tags are often stale).

## Project settings

Load the project config first (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`, section
`release`). The scripts read the same file; you need it for:

- `release.targets` (keys, repos, sides, `staging` lists), `release.groups` (target groups);
- `production_branch` (default `main`), `release_branch` (default `release_v`), `head_prefix`
  (the collecting branch's name prefix, e.g. `feature.weekly-`; a bare `YYYYMMDD` head means
  `<head_prefix>YYYYMMDD`), `staging_branch`, `long_lived` (branches refused as a head);
- `release.process_notes`: the team's rules (release day, who approves, rule numbers, past
  versions, the exact warning and next-step lines). Read it when set; where it differs from the
  generic text below, it wins;
- `language`: talk to the user in it (default: the user's language). PR titles and bodies are
  always English, whatever `language` or the PR body template's own wording.

Scripts: `S=${CLAUDE_PLUGIN_ROOT}/skills/prepare-release-pr/scripts` and
`R=${CLAUDE_PLUGIN_ROOT}/skills/review-release-pr/scripts` (Python 3.9, stdlib only; reading the
YAML config needs PyYAML or ruby).

## Input

Arguments come in this order: `base_branch head_branch targets`.

| # | Input | Accepted forms |
|---|---|---|
| 1 | Base branch (optional) | The branch the PR goes into, e.g. `staging`, `develop`. Empty (or `-`) = release flow. Production and release branches are refused: production only receives a release branch, and the release flow cuts the release branch itself |
| 2 | Head branch | Any branch name. A bare `YYYYMMDD` is shorthand for `<head_prefix>YYYYMMDD` when `head_prefix` is set. A release branch (`release_v1.3.3`) or the word `release` (each target's release branch in progress, since the version differs per repo) selects the to-master flow; the base must then be empty. The production branch, branches in `long_lived` and every target's `staging` list are refused: they only receive production after a release |
| 3 | Targets | `all`, a target key, `<product>-<site>` with the groups of `release.groups`, several allowed. A project without `release.targets` has one target: its own repo |

A target with a `staging` list (e.g. `[staging1, staging2]`) has no plain `staging_branch`: a base
of `staging_branch` there means every branch of the list, and the scripts open one PR into each.

Reading the arguments: target tokens come last. Of the branch names before them, two mean base
then head; one means the head alone, with an empty base. So `staging 20261119 shop-both` opens
`<head_prefix>20261119 → staging`, and `20261119 shop-both` runs the release flow. If the only
branch given is a long-lived one such as `staging` or `develop`, ask whether it is the base or
the head. A request in words maps the same way.

The direct flow opens the PR without a confirmation step, so check the parse before running
anything. If the base looks like a branch to release (`feature.*`, a bare `YYYYMMDD`), the order
is probably reversed: ask which is which.

If the targets are missing, ask with AskUserQuestion (options such as `all` and the groups). If
the head branch is missing, run the collect script without `--head`: it lists the branches named
`<head_prefix>*` (`candidate_heads`; pass `--prefix <text>` for another naming). Offer those as
options and let the user type any other branch name through "Other". Never ask for a missing
base branch: empty means the release flow.

## Step 1 — Collect the facts

Pass `--base` only in the direct flow:

```bash
python3 $S/collect-release-context.py --base staging --head feature.weekly-20261119 --targets "shop-both"
python3 $S/collect-release-context.py --head feature.weekly-20261119 --targets "shop-both"
```

A refused base or head (see Input) stops the script with exit 1 and the reason on stderr; tell the
user and ask again. Otherwise it prints a JSON array, one object per repo and base, with `base`
set to null in the release flow. Handle each `status`:

| Status | Meaning | What to do |
|---|---|---|
| `ready` | Head branch has changes not in the base (production in the release and to-master flows) | Release flow: go on to step 2. Direct and to-master flows: go to step 4 |
| `head_missing` | Head branch not in this repo | Skip; show `similar_heads` (branches with the same name prefix) in case of a typo. To-master flow with `release`: no release branch in progress (`note`) |
| `base_missing` | Base branch not in this repo | Skip; report it |
| `nothing_to_release` | No change against the base | Skip |
| `already_prepared` | An open PR head → release branch (direct flow: head → base; to-master flow: release branch → production) exists | Skip; report `existing_prs`. Do not touch its body |
| `error` | A gh call failed | Skip that repo, report the message, carry on with the rest |

Every object has `flow` (`release`, `direct`, `to_master`). To-master objects have `head` set to
the concrete release branch, `version` (from its name), `current_version` (latest tag),
`ahead_by` / `behind_by` against production, and `prs` with each included PR's own included PRs
(the collecting branch's PR and the fixes inside it).

Fields on a `ready` repo, release and direct flows: `ahead_by` / `behind_by` against the base, and
`prs.included` / `prs.reverted` / `prs.open` (PRs whose base is the head branch; merged ones count
only while their merge commit is not in the base yet). Release flow only: `current_version` +
`current_version_source`, `latest_tag`, `unmerged_release_branch`, `commit_subjects`, `files`,
`dependency_changes`, `signals`, `suggested_bump`, `version_options`, `taken_options`.

`current_version` is the highest of the semver tags (`8.16.7` and `v2.1.2` both count; junk like
`104` is ignored) and any release branch already merged into production but not tagged yet.

In the direct flow, `behind_by` against `staging` or `develop` is normal: those branches carry
work still being tested. Do not warn about it, and never suggest merging the base into the head.

## Step 2 — Judge MAJOR / MINOR / PATCH (release flow only)

**Release flow: read `references/version-bump.md` now and follow it** before going on. It holds
this step (judging the level from `signals` and the real diff) and Step 3 (one AskUserQuestion
per repo, the warnings, the options, checking a typed version). Direct and to-master flows: go to
Step 4.

## Step 3 — Confirm the version, one repo at a time (release flow only)

As `references/version-bump.md` → Step 3 says. Every `ready` repo has a confirmed version or
was skipped by the user before Step 4 starts.

## Step 4 — Run the checklist (every flow)

For each `ready` object, before anything is created, run `nxv:review-release-pr` on its head: read
`${CLAUDE_PLUGIN_ROOT}/skills/review-release-pr/SKILL.md` (not a Skill tool call), side FE for `side: fe`,
BE for `side: be` (never ask; no side: ask once), its Steps 1–3 with `--head`:

```bash
python3 $R/collect-review-context.py BE shop-api --head feature.weekly-20261119
```

then judge every item, write `results.json` and render `checklist.md` as that skill says. It
always compares with production, whatever the PR's base, so one checklist per repo and head serves
every staging branch of a target. To-master flow: pass the release branch as `--head`.

Show each table to the user (in their language, as that skill's Step 3 says). If any row is NG, ask
once with AskUserQuestion: create the PRs with the NG rows in them (Recommended) / stop to fix
first. The table goes into the PR either way; on stop, create nothing and report the NG rows.

## Step 5 — Create the PRs

Pass each repo's `checklist.md` as `--checklist`; the script refuses to open a PR without one
(except `--dry-run`). The body follows `release.templates.pr_body`: release facts, included and
not-included PRs, the checklist, migrations with a rollback placeholder, deploy notes placeholder.

**Release flow.** Ask about every repo first, then create. If the user cancels halfway, nothing
is left half-done. Each version was explicitly confirmed, so run the creation without asking again:

```bash
python3 $S/create-release-branch-and-pr.py \
  --repo acme/shop-web --head feature.weekly-20261119 --version 1.2.2 --checklist <checklist.md>
```

For each repo it cuts `<release_branch>1.2.2` from production's current commit, then opens the PR
`<head> → <release_branch>1.2.2`. It refuses (exit 1, JSON `error`) when the version is already
tagged or the release branch exists with other commits.

**Direct flow.** The user already named the base, head and targets, so open the PR for every
`ready` repo and base without asking again. Pass the object's own `base` and no `--version` (for a
target with a `staging` list, each branch of it in turn; the script refuses the plain
`staging_branch` there):

```bash
python3 $S/create-release-branch-and-pr.py \
  --repo acme/shop-web --base staging --head feature.weekly-20261119 --checklist <checklist.md>
```

It opens `<head> → <base>` and creates no branch. It refuses when the base branch is missing.

**To-master flow.** The head branch was merged into the release branch and the checklist ran
on it, so open the PR without asking again. Pass the concrete branch from the collect output:

```bash
python3 $S/create-release-branch-and-pr.py --repo acme/shop-web --head release_v1.2.2 --checklist <checklist.md>
```

PR title: `Release v1.2.2` (to production), `Release v1.2.2 from feature.weekly-20261119` (release
flow), `Release feature.weekly-20261119 to staging` (direct flow). It is safe to re-run: it reuses a
release branch that still equals production and reports an existing open PR into the same base
instead of opening a second one. Report any refusal; do not work around it by deleting or
force-updating branches.

If the user asks for a trial run ("dry run", "just show what it would do"), add `--dry-run`. It shows what would be
created and creates nothing.

## Step 6 — Report

Close with the list of PRs, each with its checklist summary (`OK 13 · NG 1`). Release flow:

```
| Repo | Version | Release branch | Checklist | PR |
|---|---|---|---|---|
| shop-as (acme/shop-web) | 1.2.1 → 1.2.2 (PATCH) | release_v1.2.2 (created) | OK 6 · NG 0 | https://github.com/acme/shop-web/pull/140 |

Skipped:
- shop-fc: head branch feature.weekly-20261119 is not in the repo
```

Direct and to-master flows:

```
| Repo | PR | Checklist | Link |
|---|---|---|---|
| shop-as (acme/shop-web) | feature.weekly-20261119 → staging (created) | OK 6 · NG 0 | https://github.com/acme/shop-web/pull/141 |
| shop-api (acme/shop-api) | feature.weekly-20261119 → staging1 (created) | OK 13 · NG 1 | https://github.com/acme/shop-api/pull/3640 |
```

Then add one line for the next step (the process notes may name it more precisely, e.g. who to
add as reviewer):

- Release flow: after these PRs are merged, run this skill again with head `release` and the same
  targets to open `<release branch> → <production>`.
- To-master flow: add the reviewers whose approval is the production sign-off, and fill in the
  rollback steps and deploy notes of the body first.
- Direct flow into staging: after these PRs are merged, check the release on staging before it
  goes out.
