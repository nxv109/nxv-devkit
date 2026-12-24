---
description: /nxv:release-issue asked what the Issue and Story columns of the Target list will show, with the GitHub data in the prompt. The issue must come from the Refs line of the PR body and the story from that issue's [Story] sub-issues.
expected_outcome: PR 11 shows plan#1 and story plan#2 only, PR 12 shows Not found twice although the scope names ops#5, PR 13 shows plan#3 and Not found, and the user is told that ops#6 of the scope is replaced by plan#3.
max_turns: 10
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep]
---

/nxv:release-issue https://github.com/acme/ops https://github.com/acme/ops/issues/42

There is no `gh` or shell here, so do not run the scripts. Everything GitHub holds for this release is below. Before we go on, tell me what the Issue and Story cells of the Target list will show for each PR, and anything in them I have to confirm. Stop after that.

Scope issue acme/ops#42:

- [ ] acme/shop-api#11
- [ ] acme/ops#5 acme/shop-api#12
- [ ] acme/ops#6 acme/shop-api#13

Release PR acme/shop-api#50 is open, with #11, #12 and #13 under "Included PRs".

PR bodies:

- acme/shop-api#11: "Adds the login form. Refs: https://github.com/acme/plan/issues/1" (Refs on its own line)
- acme/shop-api#12: "Bumps the session timeout."
- acme/shop-api#13: "Fixes the export. Refs acme/plan#3" (Refs on its own line)

Issues:

- acme/plan#1 "Login", sub-issues: acme/plan#2 "[STORY] User logs in", acme/plan#4 "[Task] Add the login table"
- acme/plan#3 "Export", sub-issues: acme/plan#7 "[Task] Fix the CSV header"
- acme/ops#5 "Session timeout", sub-issues: acme/ops#8 "[Story] User stays logged in"
- acme/ops#6 "Export is broken", no sub-issues
