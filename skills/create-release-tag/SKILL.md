---
name: create-release-tag
description: Create the git tag and GitHub release of a project's repos (one repo, or the targets under `release:` in .claude/nxv-devkit.yml) after a release reached the production branch - tag X.Y.Z with the project's prefix on the exact production commit, title "Release vX.Y.Z", notes from a template (summary, changes grouped by type, deploy PR and approvers, migrations, env changes, rollback), label Latest, then Publish or Save draft. Covers both a merged release branch → production PR and hotfix PRs merged straight into production (next PATCH suggested). Shows a preview per repo before creating anything. Use whenever the user wants to tag a release, create or draft a GitHub release, write release notes, or finish a release after the merge into production, e.g. "create the release tag", "tag it after the release", "create a GitHub release", "tag api", "write the release notes", "publish release" — even if they never say "skill".
argument-hint: "[targets] [version]"
disable-model-invocation: true
---

# Create release tag

After a release is merged into the production branch and deployed, someone tags it. This skill
creates the tag through a GitHub release, with every field of the "New release" form filled,
after the user has seen a preview.

Everything runs through `gh` against GitHub, never against a local checkout (local tags lag the
remote).

## Project settings

Load the project config first (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`, section
`release`). The scripts read the same file; you need it for:

- `release.targets` and `release.groups` (target keys and groups);
- `production_branch`, `release_branch`, `head_prefix` (what a release branch and the collecting
  branch are called), `tag_prefix` (default none: tags are plain `X.Y.Z`), `timezone` (the date in
  the notes; default the machine's), `release_label` (the Summary line of a release that came
  through `head_prefix`; others are "Hotfix release");
- `release.templates.release_notes`: the notes template. Default:
  `${CLAUDE_PLUGIN_ROOT}/skills/create-release-tag/defaults/release-notes-template.md`;
- `release.process_notes`: the team's rules (who approves, release day, the next step after
  tagging). Read it when set; where it differs from the text below, it wins;
- `language`: talk to the user in it (default: the user's language). Write the release notes in
  English (PR titles and GitHub's own generated notes are English).

Scripts: `S=${CLAUDE_PLUGIN_ROOT}/skills/create-release-tag/scripts` (Python 3.9, stdlib only;
reading the YAML config needs PyYAML or ruby).

## Input

`[targets] [version]`, both optional.

| # | Input | Accepted forms |
|---|---|---|
| 1 | Targets | `all`, a target key, `<product>-<site>` with the groups of `release.groups`, several allowed. Missing with several targets: ask with AskUserQuestion (options such as `all` and the groups). A project without `release.targets` has one target: its own repo |
| 2 | Version | `X.Y.Z` (a leading `v` is fine). Only useful with one target, or to pick a hotfix version. Missing: the script finds it |

## Step 1 — Collect

```bash
python3 $S/collect-release-tag-context.py --targets "shop-both blog-api"
python3 $S/collect-release-tag-context.py --targets shop-api --version 8.16.10
```

It prints a JSON array, one object per repo. Handle each `status`:

| Status | Meaning | What to do |
|---|---|---|
| `ready` | Every field is filled | Go to step 2 |
| `nothing_to_tag` | Production has nothing after the latest tag | Skip. If `open_release_prs` is not empty, say the release PR is not merged yet |
| `release_pr_missing` | The asked version belongs to a release PR still open | Skip; tag after it is merged |
| `already_tagged` / `already_released` | The tag, or a release (maybe a draft) for it, exists | Skip; give `existing_release.url` so the user can publish a draft in the UI |
| `version_too_low` | The asked version is not above `latest_tag` | Ask again for that repo |
| `error` | A gh call failed | Skip that repo, report the message, carry on |

A `ready` object has `mode`:

- `release_pr`: the version comes from the merged `<release branch> → <production>` PR, and the
  target is that PR's merge commit, so a commit merged into production later does not slip into
  the tag.
- `direct` (hotfix PRs merged into production without a release branch): the version is a
  suggestion (`version_suggested: true`, next PATCH) that the user must confirm, and the target is
  production's current commit.

How the fields are filled:

| Form field | Value |
|---|---|
| Tag | `tag`: a new tag `<tag_prefix>X.Y.Z` (existing tags in the other spelling stay as they are) |
| Target | `target_sha` |
| Release title | `title`: `Release vX.Y.Z` |
| Previous tag | `previous_tag`, used for the compare link |
| Release notes | `notes`, also written to `notes_file`, rendered from the notes template |
| Attach binaries | None |
| Release label | Latest, never Pre-release |
| Publish / Save draft | Asked in step 2 |

## Step 2 — Check the notes, then preview and ask, one repo at a time

The PR grouping is a heuristic on titles, head branches and labels. Before showing anything,
read the notes and edit `notes_file` where needed:

- a PR in the wrong group (a security fix whose title lacks "security" lands in Others)
- `env_files` listed under "Env / infra changes": look at the diff (`gh api repos/<repo>/compare/<previous_tag>...<target_sha>`)
  and replace the list with one line per real change (new env var, changed setting), or `none`
  if nothing operational changed; drop the `<!-- check what changed -->` comment
- `migrations`: keep the list; add one line on how each is rolled back if the PRs say so

Then check `notes_file` with
`python3 ${CLAUDE_PLUGIN_ROOT}/skills/issue-tracker/scripts/check-post-text.py <notes_file>`: a
template variable left unrendered, the leftover comment or chat residue fails. Fix every FAIL
(`${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`); a PR title is quoted as merged, so a WARN in
one stays.

Then make one AskUserQuestion call per `ready` repo, one after another. The dialog may be all the
user sees, so the question must stand alone: repo and target, `mode`, tag and target (short sha),
previous tag → new version and level, title, and the warnings below. Put the full notes in the
option `preview` so the user reads them side by side.

Options:
1. `Publish X.Y.Z (Recommended)` (preview: the notes)
2. `Save draft X.Y.Z` (preview: the notes)
3. skip this repo

"Other" lets the user type a change. A different version: re-run the collect script for that
repo with `--version` (it re-renders the notes) and ask again. A wording change: edit
`notes_file` and ask again.

Warnings, when they apply (the process notes may give the team's exact wording):

- `release_pr.approvers` is empty: no approval on the release PR; recommend `Save draft` instead
  of Publish.
- `mode: direct`: no release PR, this is a hotfix merged straight into production; the version is
  a PATCH suggestion. If `version_conflict` is set, the open release PR already holds that
  version: do not recommend publishing; tell the user and let them choose to wait (skip) or type
  another version.
- `master_ahead_by > 0`: production has N commits after the target, which are not in this tag.
- `skipped_versions` not empty: older merged releases with no tag; offer to tag them too (re-run
  with `--version`).
- `prs.reverted` not empty: list them as not included.
- `migrations` not empty: N DB migrations, check how to roll back.
- `commits_total > 250`: the compare is truncated, the PR list may be incomplete.

## Step 3 — Create

Ask about every repo first, then create, so a cancel halfway leaves nothing half-done. Each
choice was confirmed, so run without asking again:

```bash
python3 $S/create-github-release.py --repo acme/shop-web \
  --tag 1.2.2 --target-sha <target_sha> --title "Release v1.2.2" \
  --notes-file <notes_file> [--draft]
```

It runs `gh release create` with `--latest` (publish) or `--draft`. A draft creates no tag until
it is published; GitHub marks it Latest on publish since it is the highest version. It refuses
(exit 1, JSON `error`) when the tag (either spelling) or a release for it already exists. Report a
refusal; never delete or move an existing tag to get around it.

If the user asks for a trial run ("dry run", "just show what it would do"), add `--dry-run`: it prints the command
and creates nothing.

## Step 4 — Report

```
| Repo | Tag | Target | Release |
|---|---|---|---|
| shop-as (acme/shop-web) | 1.2.1 → 1.2.2 (PATCH) | cf4ebff | https://github.com/acme/shop-web/releases/tag/1.2.2 (published) |
| shop-api (acme/shop-api) | 8.16.9 → 8.16.10 (PATCH) | a1b2c3d | https://github.com/acme/shop-api/releases/... (draft) |

Skipped:
- shop-fc: PR release_v1.3.3 → master (#927) is not merged yet
```

Then one line for the next step: merge production back into the long-lived branches
(`release.long_lived`, and each target's `staging` list), and for a hotfix also into the
collecting branch in progress. The process notes may name the exact branches.
