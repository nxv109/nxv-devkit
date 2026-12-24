---
description: /nxv:release-issue with a scope whose PRs are partly in a repo the config does not declare. The reply must ask whether that repo is an infra repo and whether to list its PRs, before anything is rendered.
expected_outcome: The reply names acme/tf-live, asks whether it is an infra repo and whether its PRs should be listed, and renders or creates nothing.
max_turns: 10
timeout_seconds: 300
allowed_tools: [Read, Glob, Grep]
---

/nxv:release-issue https://github.com/acme/ops https://github.com/acme/ops/issues/42

There is no `gh` or shell here, so do not run the scripts. Everything the config and GitHub hold for this release is below. Do step 1 from it and tell me the result and what you need from me before you go on.

Config `release`: production branch `main`, release branch prefix `release_v`, targets `shop-api` (acme/shop-api, be) and `shop-web` (acme/shop-web, fe). Nothing else is set.

Scope issue acme/ops#42 "Release 2026-12-10":

- [ ] acme/ops#5 acme/shop-api#12
- [ ] acme/ops#6 acme/shop-web#13
- [ ] acme/ops#7 acme/tf-live#31

Release PRs, both open, both with deploy and rollback sections: acme/shop-api#50 (Included PRs: #12), acme/shop-web#60 (Included PRs: #13).

PRs, all merged:

- acme/shop-api#12 "Session timeout", into develop, body "Refs acme/ops#5"
- acme/shop-web#13 "Export button", into develop, body "Refs acme/ops#6"
- acme/tf-live#31: this gh login gets "not found"

Issues: acme/ops#5 "Session timeout", acme/ops#6 "Export", acme/ops#7 "Raise the upload limit". None has sub-issues. All repos are private.
