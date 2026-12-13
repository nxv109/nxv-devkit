# Release checks of a release PR (default)

The second part of each "2.x PR checklist" artifact of nxv:create-release-issue, after the
pre-release checklist of the side (`release.checklists.fe` / `.be`). A project replaces this file
through `release.checklists.release_checks`. Keep the `## BE` / `## FE` headings and one
`- Name: OK when ...` line per item.

## BE

- Review Status: every review comment (people or bots) is fixed or answered with a reason
- CI Status: every required check passes; a failing one has its reason written in the PR
- Commits: the PRs in the release match the Target list, nothing more or less
- Migration Plan: when each migration and data script runs (before or after the deploy) is agreed

## FE

- Review Status: every review comment (people or bots) is fixed or answered with a reason
- CI Status: every required check passes; a failing one has its reason written in the PR
- Commits: the PRs in the release match the Target list, nothing more or less
- BE Dependency: an API this release needs is deployed before or together with it
