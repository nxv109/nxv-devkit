---
name: review-release-pr
description: Run the pre-release checklist on a project's release PRs (or a branch), comparing the head with the production branch, then ask where the result goes (release issue, PR body, nowhere). First argument FE (frontends, 7 items by default) or BE (APIs, 15 items by default - schema, migrations and table locking, caching, race conditions, queues, env, sensitive data, policies, public endpoints, skipped tests and silenced checks); a project can replace either checklist. Then targets from `release:` in .claude/nxv-devkit.yml or PR links; none = every open release branch → production PR of that side. Use whenever the user wants to check, review or run the checklist on a release PR or release branch before release, e.g. "review release PR", "check release FE", "BE checklist before the release", "check the release_v PR", "review before merging into master", "update the checklist in the PR" — even if they never say "skill". Not for reviewing an ordinary feature PR or a go / no-go call (code review / shipping-and-launch).
argument-hint: "FE|BE [targets | PR links] [--head branch]"
disable-model-invocation: true
---

# Review release PR

Before a release branch goes into production, someone runs a checklist on what the release
brings. This skill runs it: it compares the branch with the production branch, judges every item
OK or NG, and writes the result where the user chooses: the release issue, the PR, or nowhere.

## Project settings

Load the project config first (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`, section
`release`). The scripts read the same file themselves; you need it for:

- `release.targets`: the target keys, their repo, side (`fe` / `be`) and stack.
- `release.checklists.fe` / `.be`: the checklist of each side. Default:
  `${CLAUDE_PLUGIN_ROOT}/skills/review-release-pr/defaults/{fe,be}-checklist.md`. Read the one for
  the side before reviewing; the `## N. Name` headings are the items.
- `release.process_notes`: the team's own rules (who approves, which rule a step follows). Read it
  when set; where it differs from the text below, it wins.
- `language`: talk to the user in it (default: the user's language). What goes into the PR (the
  notes) is always English.

Scripts: `S=${CLAUDE_PLUGIN_ROOT}/skills/review-release-pr/scripts` (Python 3.9, stdlib only,
`gh` and `git` on PATH; reading the YAML config needs PyYAML or ruby).

## Input

`FE|BE [targets | PR links] [--head branch]`

| # | Input | Accepted forms |
|---|---|---|
| 1 | Side (required) | `FE` = frontends, `BE` = APIs (the `side` of each target). Case does not matter. If it is missing, ask with AskUserQuestion (FE / BE). Do not guess it from the targets |
| 2 | Targets or PRs (optional) | `all`, a target key, a product (`shop` = every target of that product on the side), `<product>-<site>` with the groups of `release.groups` (`shop-both`, `both-api`). A PR as a URL or `<target>#<number>` (`shop-api#964`). Nothing = every target of the side |
| 3 | `--head <branch>` (optional) | Review that branch of each target, with or without a PR. nxv:prepare-release-pr uses this before it opens a PR. Not with PR links |

A project without `release.targets` has one target: its own GitHub repo (from `git remote`).

Without a PR number or `--head`, the script takes the open PRs into the production branch whose
head is a release branch (`release.release_branch` + `X.Y.Z`, or a legacy prefix). A PR given by
link is reviewed whatever its head or base. The comparison is always `<production>...<head>`: the
code that would reach production.

## Step 1 — Collect the evidence

```bash
python3 $S/collect-review-context.py BE
python3 $S/collect-review-context.py FE shop-fc blog
python3 $S/collect-review-context.py BE https://github.com/acme/shop-api/pull/964
python3 $S/collect-review-context.py BE shop-api --head feature.weekly-20261119
```

It reads PR data through `gh`, and the code from a bare blobless clone per repo in
`<tmp>/nxv-release-review/` (only the touched files are downloaded; later runs only fetch). A
local checkout of the project is never used. It prints a JSON array, one object per PR or branch
(first run per repo: about 15 s).

| `status` | Meaning | What to do |
|---|---|---|
| `ready` | Evidence collected | Step 2 |
| `no_release_pr` | No open release PR into production in that repo | One line in the report |
| `error` | A gh / git call failed (a missing branch shows up here) | Report the message; carry on with the others |

Fields of a `ready` object (the checklists say which item uses which):

- `head`, `head_sha`, `compared`, `ahead_by`, `behind_by`, `conflicts_with_master` (files that
  conflict if merged into production now), `paired_targets`, `stack`, `checklist`; with a PR also
  `pr`, `url`, `title`, `pr_base`
- `clone`: path of the clone, for `git -C <clone> show <head>:<file>` and similar
- `files.app` / `files.test` / `files.skipped` (lockfiles, generated API docs), as `"<status> <path>"`
- `diff_app` (file, `diff_app_lines` long), `diff_test`
- `merges`: `merge_commits`, `with_resolution` (sha, subject, conflicted files), `path` of the
  `git show --remerge-diff` output
- `env`: `vars`, `credentials`, `example_file`
- `secrets`: `values` (masked), `sensitive_files`
- `hints`: lines grouped by checklist item, by the target's `stack`. `node`: `api_calls`,
  `error_handling`. `rails`: `routes`, `auth_skip`, `policies`, `caching`, `race`,
  `third_party`, `workers`, `migrations`. Other stacks: none
- `rails` stack only: `schema` (null when `db/schema.rb` is unchanged), `new_files`. BE only:
  `removed_files`
- `floor`: moves in the release that lower the quality bar (`rule`, `where`): new suppressions,
  skipped or focused tests, deleted test files, removed assertions, unfinished work. Locations
  only, never the line text
- `context`: path of `context.json` (this object), the input of Step 3

`hints` are pointers found by regex, not verdicts. An item with no hint is not automatically OK,
and a hint is not automatically a finding.

To check the other side of the API contract (`paired_targets`: same product, other side), search
the paired repo on production, or on its release branch with `--ref`:

```bash
python3 $S/grep-paired-repo.py shop-fc "auth/(google_auth|apple_auth)" -- src
```

## Step 2 — Judge every item

For each `ready` object, read `diff_app` in full (in chunks if long; `diff_test` only when an item
needs it), then go through every item of its `checklist` in order, with the method and the
OK / NG rules written there. The result is **OK** or **NG**, nothing else:

- **OK**: checked and nothing wrong, including an item that does not apply (no migration, no new
  call). Note `-`.
- **NG**: a defect in the code, or something the code cannot answer (an ENV key on the hosting
  side, the deploy order). The note says why, in English, with `file:line` or the merge sha;
  for the second kind it starts with `To confirm:` and says exactly what to check. Several
  problems in one item go in the same note, separated by `<br>`. Secrets stay masked.

Before writing a defect NG, confirm it at the head (`git -C <clone> show <head>:<file>`): a later
commit may already have fixed it.

Write the verdicts to a JSON file next to `context.json` (e.g. `<out_dir>/results.json`), one
entry per item:

```json
[{"item": "Schema Check", "result": "OK", "note": "-"},
 {"item": "API Compatibility", "result": "NG", "note": "Removes POST /auth/google_auth; shop-fc master still calls it in src/services/authService.ts:80"}]
```

With three or more objects, you may hand each one to a subagent in parallel. Give it the JSON
object, the checklist file path, the script paths and this step; then check its NG rows yourself
before Step 3.

## Step 3 — Render the table

```bash
python3 $S/render-checklist.py --context <context.json> --results <results.json>
```

It checks that every item of the checklist is there once with OK or NG and that each NG has a
note, then writes `checklist.md` next to `context.json`: the PR body section, between the markers
`<!-- review-release-pr:start -->` and `<!-- review-release-pr:end -->`. If it refuses, fix the
results file and run it again.

Show the user each table in their language: the same rows, the notes translated, all items listed.

```
shop-api #964 (master...release_v2.1.5 @ 5fe2af6): OK 13 · NG 1

| Check Item | Result | Note |
|---|---|---|
| Schema Check | OK | - |
| ... | | |
| API Compatibility | NG | <note in the user's language> |
```

Then one line per target with nothing to review (no open release PR, or the error).

## Step 4 — Ask where the result goes, then write it

When called from nxv:prepare-release-pr (`--head`), stop after Step 3: that skill puts
`checklist.md` into the PR it opens. A branch reviewed without a PR ends there too.

For existing PRs, write nothing to GitHub before this question is answered; a request to review is
not a go-ahead. One AskUserQuestion for all the PRs reviewed, naming them: "Where should the
checklist result of <PRs> be written?" Options:

1. `Release issue`: the "Pre-release checklist" part of each PR's "PR checklist" artifact on the
   GitHub release issue. OK ticks the box, NG leaves it unticked with the note below it.
2. `PR body`: the result table in the body of each PR; an earlier table is replaced.
3. `Do nothing`: the result stays in this conversation.

Before writing, check each `checklist.md` with
`python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <checklist.md>`
and fix every FAIL in the notes you wrote (`${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`):
edit `results.json` and render again.

**Release issue.** Use the issue URL the user gave; without one, ask for it in one short question,
never guess. Then for each PR:

```bash
python3 $S/update-issue-checklist.py --issue <issue-url> --repo acme/shop-api --pr 964 --checklist <checklist.md>
```

It finds the PR's artifact (made by nxv:create-release-issue) and changes only the pre-release
boxes. Report the artifact link with the `ticked` and `ng` counts, and name every item in
`not_in_artifact`. When the issue has no artifact for the PR, report the error; do not write to
the PR body instead.

**PR body.** For each PR:

```bash
python3 $S/update-pr-checklist.py --repo acme/shop-api --pr 964 --checklist <checklist.md>
```

It replaces the section between the markers (a re-check after fixes), or appends it when the PR
has none; the rest of the body is kept. Report each PR link with `replaced` / `appended`.
