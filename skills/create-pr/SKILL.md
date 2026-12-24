---
name: create-pr
description: Open a pull request for the current change on GitHub - branch, stage only this change's files, commit, push, then `gh pr create` with a body written from the plugin's PR body template (Summary as the smallest visual of the change, Evidence before / after, Merge Danger with door and blast radius, the ticket link), checked by the post-text check and always in English. Screenshots are never uploaded by the skill - the body names each one and the user attaches it. Use whenever the user wants a pull request opened, e.g. "open a PR", "create the pull request", "raise a PR for this fix", "push this and open a PR" - even when they never say "skill" and the change came from outside /nxv:test. Not for release PRs (use prepare-release-pr) and not for checking a PR in a browser (use test-pr-e2e).
argument-hint: "[ticket] [repo] [type] [base:<branch>]"
---

# Create a pull request

One flow for every PR that is not a release PR, so the body always has the same shape whether the
change came through `/nxv:test`, `/nxv:build` or a plain request. `/nxv:test` calls this skill at
its "Create the PR" step; the user can also ask for it directly.

## Project settings

Load the project config (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`). You need:

- `base_branch` (default: `upstream/HEAD`, then `upstream/main`, then `upstream/develop` when a remote named `upstream` exists, else `origin/HEAD`, then `main`, then `develop`): the PR's base;
- `pr.repo` (default: the repo of the remote `base_branch` names): the repo that receives the PR;
- `repos`: in a multi-repo layout, run the steps once per repo that has changes;
- `pr.skill`: set to a skill other than this one → invoke it with `pr.args` filled in and stop; its
  text still follows "Rules" below;
- `language`: talk to the user in it. The PR title and body are English, whatever it says.

## Input

`[ticket] [repo] [type] [base:<branch>]`, all optional; `/nxv:test` passes them in the same order as `pr.args`.

- **ticket**: an issue ref (`<owner>/<repo>#<n>`, a GitHub issue URL, a Redmine URL). Missing →
  take it from the branch name, the commits or the conversation; still none → ask once. A change
  with no ticket says "Ticket: none".
- **type**: `fix` for a bug, else `feat`, `refactor`, `perf`, `docs`, `chore`. Missing → read it
  off the diff.
- **base** (`base:<branch>`): the PR's base, in place of `base_branch` (`/nxv:fix-conflict` passes the
  target it merged into).

The evidence comes from the conversation: the red and green test runs, the verify screenshots,
what was and was not verified. Nothing there → say so in the body, never invent it.

## Step 1 — Branch and commit

Follow the project's own conventions (CLAUDE.md, CONTRIBUTING) when they exist.

1. On the default branch → create a branch: `fix/<ticket>-<slug>` for a bug, `feat/…` otherwise.
   The commits already made stay on it; leave the local default branch where it is and tell the
   user it is ahead of its remote.
2. Uncommitted changes of this work → stage those files by path, never `git add -A`, then commit
   per `${CLAUDE_PLUGIN_ROOT}/references/commit-message.md` with the ticket id. Nothing to stage
   and commits already ahead of the base → do not commit again. Uncommitted changes that are not
   this work → leave them alone and say so.
3. Push the branch (`git push -u origin <branch>`). Never force-push.

## Step 2 — Write the body

Write it to a scratchpad file, from `${CLAUDE_PLUGIN_ROOT}/references/pr-body-template.md`: Summary
as the smallest visual of the change, Evidence before / after, Merge Danger, the ticket link, `Refs`.
The repo has its own template (`.github/pull_request_template.md` or similar) → fill that one and
fit the sections into it.

- **Title:** `<type>(<ticket>): <title>`, English, 72 characters at most.
- **Ticket:** a GitHub issue → `<owner>/<repo>#<n>` or its URL; a Redmine ticket → its URL.
- **Refs:** for each GitHub ticket, look up its parent issue:
  `gh api repos/<owner>/<repo>/issues/<n>/parent --jq .html_url`. It prints a URL → `Refs: <that URL>`.
  It fails with "No parent issue found" → `Refs:` with the ticket itself. Any other error → also the
  ticket itself, and tell the user the parent could not be read. The line stays in a body that
  follows the repo's own template. Redmine ticket or no ticket → no `Refs` line.
- **Screenshots:** you cannot upload an image, so a file path or a `![]()` to a local file is
  never written. For each screenshot, keep the Evidence line as text and add a line
  `Screenshot: attach <file name> here`. Do not commit the image either.
- **Not verified:** a check that did not run → "Not verified on <platform>" and the reason.

Then run the post-text check on the file (`${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`)
and fix every FAIL before creating the PR.

## Step 3 — Create it

```bash
gh pr create --base <base> --title "<title>" --body-file <file>
```

`<base>` is the `base:` input when given, else `base_branch` without its remote prefix (`origin/`
or `upstream/`).

**Fork:** when `pr.repo` is not the repo the branch is pushed to (`git remote get-url <push remote>`;
a base on `upstream` while you push to `origin`), name both sides, because `gh` would otherwise
open the PR in the fork:

```bash
gh pr create --repo <pr.repo> --head <push-owner>:<branch> --base <base> --title "<title>" --body-file <file>
```

`<push-owner>` is the owner part of the push remote's URL. The branch has to be pushed to that
remote first. A PR for this branch already exists →
`gh pr edit` its body instead of opening a second one (`gh pr view --repo <pr.repo> <owner>:<branch>` finds it on a fork). Never merge it, never mark it ready for
review on the user's behalf if it was opened as a draft.

## Step 4 — Hand over

Reply with the PR URL, then the screenshots still to attach: for each, its **full path on the
user's machine** and the Evidence line it belongs to. The user drags each file into the PR
description on GitHub and deletes its `Screenshot: attach …` line. No screenshots → say that none
are owed.

## Rules

- Title and body are English. A skill from `pr.skill` that wrote another language → rewrite it
  with `gh pr edit`.
- The body never carries an absolute path, an AI attribution line or a `Co-Authored-By` trailer.
- One PR per repo, covering every task in the commit range.
- A body line that claims a check must match a check that ran.
