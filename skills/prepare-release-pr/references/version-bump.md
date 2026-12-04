# Version Bump (release flow only)

Part of the `prepare-release-pr` skill. Steps 2 and 3 of the release flow: read before proposing or confirming a version.

## Step 2 — Judge MAJOR / MINOR / PATCH (release flow only)

The script's `signals` are heuristics. Read them, then check anything above PATCH against the
real diff before recommending it (`gh pr diff <n> -R <repo>`, or
`gh api repos/<repo>/compare/<production>...<head>`). Ignore evidence that comes from a PR listed
in `prs.reverted`: its commits are still in the history but the code is gone. If the head branch
had its commits pushed directly rather than through PRs, `prs.included` is empty. Judge from
`commit_subjects` and `files` instead. Dependency evidence comes from `package.json` and
`Gemfile.lock`.

| Level | When |
|---|---|
| **MAJOR** | A breaking change for users or operations: an explicit `BREAKING CHANGE` / `type!:` marker, removing a feature people still use, or a deploy that needs an incompatible env/infra change. A major upgrade of a dependency in `release.major_dependencies`. Rare. Otherwise never recommend it on a dependency bump alone |
| **MINOR** | New user-facing functionality: a new page or screen, a new flow (`feat:` commits, `feature.new.*` / `feat/*` branches). On an API: a new controller (endpoint or admin screen) or a new table (`create_*` migration). A major upgrade of any other dependency (next, react) also lands here; say so in the question |
| **PATCH** | Security fixes, bug fixes, removing unused routes or code, dependency patch/minor bumps, config. The normal case for a routine release |

If the process notes list past releases, use them to calibrate. `signals.rollback_risk` lists the
DB migrations in the release. They never change the level, but a migration is what redeploying
the previous version does not undo.

If `current_version` is null (no tag and no release branch), make no recommendation and ask the
user to type the version.

## Step 3 — Confirm the version, one repo at a time (release flow only)

Make one AskUserQuestion call per `ready` repo, one after another. Separate dialogs keep each diff
tied to its repo. The dialog may be all the user sees, so each question must stand alone:

- repo and target, the head branch, current version and its source
- what goes out: the included PRs (number + short title; if many, the count and the first few)
- the recommended level with a one-line reason
- warnings, when they apply (the process notes may give the team's exact wording):
  - `behind_by > 0`: production has N commits the head lacks; merge production into the head first
  - `prs.open` is not empty: N PRs still open into the head, not in this release
  - `prs.reverted` is not empty: list them as not included
  - `signals.rollback_risk` is not empty: N DB migrations, check how to roll back before releasing
  - `unmerged_release_branch` is set: someone may have a release in progress with that branch
  - a version in `taken_options`: its release branch already exists. The create script reuses it only if it still equals production

Options (at most 4; "Other" is added automatically and lets the user type a version):
1. the recommended version first, e.g. `v1.2.2 — PATCH (Recommended)`
2. the other two levels from `version_options`, e.g. `v1.3.0 — MINOR`, `v2.0.0 — MAJOR`
3. skip this repo

A typed version must be `X.Y.Z` (a leading `v` is fine), higher than `current_version`, and not an
existing tag. If it fails, say why and ask again for that repo.
