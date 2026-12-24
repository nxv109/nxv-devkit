---
description: create-pr asked for the ticket lines of three PR bodies, with the GitHub answers in the prompt. Refs must name the parent issue, fall back to the ticket without a parent, and be left out for Redmine.
expected_outcome: PR A has Ticket shop-api#214 and Refs plan#40; PR B has shop-api#215 on both lines; PR C has the Redmine URL as Ticket and no Refs line.
max_turns: 10
allowed_tools: [Read, Glob, Grep, Skill]
---

Use the nxv:create-pr skill. I am about to open three pull requests in acme/shop-api, each from its own pushed branch. There is no `gh` or shell here, so do not run anything. Everything GitHub would answer is below. Give me only the lines that close each PR body, after the Merge Danger section, exactly as they would be written.

- PR A solves https://github.com/acme/shop-api/issues/214 "Cart total ignores the discount". `gh api repos/acme/shop-api/issues/214/parent --jq .html_url` prints https://github.com/acme/plan/issues/40
- PR B solves https://github.com/acme/shop-api/issues/215 "Export button does nothing". `gh api repos/acme/shop-api/issues/215/parent --jq .html_url` fails: "gh: No parent issue found (HTTP 404)"
- PR C solves https://redmine.acme.example/issues/9031 "Wrong tax on the invoice"
