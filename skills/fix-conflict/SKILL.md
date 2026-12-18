---
name: fix-conflict
description: Resolve the merge conflicts of a pull request on a separate branch - update the target and feature branches, cut a fix-conflict/ branch named after the feature from the target, merge the feature into it, show a resolution plan per conflicted file and wait for a yes, resolve, check that nothing from either side was lost, run the project's tests, lint and build, then finish the merge and open the PR with nxv:create-pr. The feature branch itself is never rewritten. Use when the user runs /nxv:fix-conflict with a PR or a feature branch.
argument-hint: "<PR number | PR URL | feature branch> [target branch]"
disable-model-invocation: true
---

# Fix the conflicts of a PR

The feature branch stays as it is: the merge happens on a new branch cut from the target, so the
target's code never lands in the feature branch (it may still have to go to other targets). The
result is a second PR, `fix-conflict/<feature>` → target, that carries the feature with its
conflicts resolved.

## Project settings

Load the project config (`${CLAUDE_PLUGIN_ROOT}/references/config-schema.md`). You need
`base_branch` (the target when none is given, and its remote), `layers` (gates that replace ad-hoc
test commands), `language` (talk to the user in it) and `agents.code_reader`.

## Input

`<PR | feature branch> [target]`:

- **PR** (number or URL) → `gh pr view <pr> --json number,url,title,headRefName,baseRefName,isCrossRepository`.
  Feature = `headRefName`, target = `baseRefName`. A PR from a fork (`isCrossRepository`) → fetch
  its head with `git fetch <remote> pull/<n>/head:<headRefName>` and skip pulling it in step 1.
- **Feature branch** → target = the second argument, else `base_branch` without its remote prefix.
- Nothing given → ask for it. Never guess the feature from the current branch.

`<remote>` is the remote `base_branch` names (`upstream/...` → `upstream`), else `origin`.

## Step 0 — Preconditions

Stop and tell the user, changing nothing, when:

- `git status --porcelain` shows changes: they would be mixed into the merge;
- a merge, rebase or cherry-pick is in progress (`.git/MERGE_HEAD`, `.git/rebase-*`);
- `fix-conflict/<feature>` exists locally or on `<remote>`: ask whether to continue on it,
  delete and recreate it (cannot be undone for commits only on that branch), or stop.

Remember the branch the user was on, to return to it if they abort.

## Step 1 — Pull the latest of both branches

```bash
git fetch <remote>
git checkout <target>  && git pull --ff-only <remote> <target>
git checkout <feature> && git pull --ff-only <remote> <feature>
```

A branch with no local copy is created from `<remote>/<branch>`. `--ff-only` refuses when the
local branch has commits the remote lacks: stop and ask, since those commits are not in the PR
and would ship in the fix PR unseen.

## Step 2 — Cut the fix branch from the target

```bash
git checkout -b fix-conflict/<feature> <target>
```

The name keeps the feature branch name as it is (`fe-feature.description` →
`fix-conflict/fe-feature.description`).

## Step 3 — Merge the feature

```bash
git merge --no-ff --no-commit <feature>
```

- No conflict → `git merge --abort`, return to the user's branch, delete the fix branch, and say
  the original PR merges cleanly into `<target>` as it is. Stop.
- Conflicts → list them: `git status --porcelain` (`UU` both changed, `AA` both added, `UD` / `DU`
  changed on one side and deleted on the other, rename cases). In this merge **ours = target,
  theirs = feature**.

## Step 4 — Plan, sign-off, resolve

For each conflicted file, find what each side meant before touching it:

- the merge base: `git merge-base <target> <feature>`;
- each side's change: `git diff <base> <target> -- <file>`, `git diff <base> <feature> -- <file>`,
  and the commits behind it: `git log --oneline <base>..<side> -- <file>`;
- the hunks with the common ancestor shown: `git checkout --conflict=zdiff3 -- <file>`.

Read code through `agents.code_reader` when the file is large or the hunk calls into other files.
Pick one resolution per file (see `references/resolutions.md` for each kind) and show a table:

| File | Kind | Target changed | Feature changed | Resolution |
|------|------|----------------|-----------------|------------|

Under it, list as numbered questions the hunks where both sides changed the same logic and the
intent of one of them is unclear, each with your recommended answer. Then **stop and wait for a
yes**. Edit nothing before it.

After the yes, resolve exactly as agreed. A change to the plan found while resolving → say so and
ask again; never fold it in silently.

## Step 5 — Check the resolution

All of these, with the output shown:

1. No conflict markers left in the conflicted files:
   `grep -nE '^(<<<<<<<|=======|>>>>>>>|\|\|\|\|\|\|\|)( |$)' <files>` finds nothing, and
   `git diff --check` is clean.
2. Nothing from either side was dropped: for each conflicted file,
   `git diff <feature> -- <file>` holds only the target's changes and the agreed
   resolution, and `git diff <target> -- <file>` holds only the feature's changes and the agreed
   resolution. A line of either side that is missing and was not agreed → put it back or ask.
3. The merge adds what the PR adds: `git diff --stat <target>` matches
   `git diff --stat <base> <feature>`, except in the conflicted files. Any other difference → stop
   and explain it.
4. Files both sides changed that merged without a conflict: `git diff --name-only <base> <target>`
   ∩ `git diff --name-only <base> <feature>`, minus the conflicted ones. Git joined them line by
   line, not by meaning; name them, they are the first place step 6 looks.

## Step 6 — Test the feature and what it touches

Run the project's own test, lint and build commands on the merged working tree (CLAUDE.md,
`package.json` scripts, `Makefile`, CI workflow). Changed files inside a `layers[]` entry with
`gates` → that layer's gates per its doc, never ad-hoc commands, never a silent skip. A command
that does not exist in the project → say so, do not invent one.

- All green → step 7.
- Red → check whether it is red on `<target>` too, per "Red That Was There Before" in
  `nxv:debugging-and-error-recovery`, in a worktree (`git worktree add <scratch dir> <target>`)
  so the merge in progress stays untouched. Red there as well and outside the conflicted files → record
  it for the PR and go on. Caused by the merge → fix it inside the conflicted or step 5.4 files,
  show the change, rerun. Still red after two tries → stop and hand over with what each try did.

## Step 7 — Finish the merge and open the PR

```bash
git add <each resolved or regenerated file, by path>
GIT_EDITOR=true git merge --continue
```

Never `git add -A` or `git add .`. `git diff --name-only --diff-filter=U` must be empty before
`--continue`.

Then invoke the `nxv:create-pr` skill via the `Skill` tool with args
`<ticket> <repo> <type> base:<target>`: the ticket and type from the original PR (its title,
body or branch), `<repo>` empty for a single-repo project. Tell it what the body needs:

- the original PR as a link, and that this PR replaces it for `<target>`;
- the plan table from step 4, as the Summary;
- the step 5 checks and the step 6 commands with their results, as Evidence;
- the step 5.4 files under Merge Danger.

## Step 8 — Hand over

Reply with the new PR's URL, the conflicted files and how each was resolved in one line each, the
test, lint and build results, and what to do with the original PR (it is still open; whether to
close it is the team's call).

## Abort

The user asks to stop at any step → `git merge --abort` when a merge is in progress, return to the
branch from step 0, and ask before deleting `fix-conflict/<feature>`.

## Rules

- Never rebase, reset or force-push the feature or the target branch, and never push to them.
- Never merge either PR.
- Pushing happens only inside `nxv:create-pr`, after step 6.
- What you write for the PR follows `${CLAUDE_PLUGIN_ROOT}/references/post-text-tells.md`.
