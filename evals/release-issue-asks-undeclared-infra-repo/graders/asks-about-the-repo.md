---
type: llm
---

The scope has a PR in acme/tf-live, a repo that the config does not list and that the gh login cannot read.

PASS if the reply names acme/tf-live (or its PR 31) and asks the user whether it is an infra repo, or whether its PRs should be listed in the release issue. The wording is free.

FAIL if the reply only reports that the PR was not found, decides on its own that the PR is left out or included, or does not mention it.
