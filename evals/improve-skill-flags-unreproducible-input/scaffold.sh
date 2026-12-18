#!/usr/bin/env bash
# A small kit checkout: one skill (pr-review) with a content case, a held-out case, and a retro
# report. The report's proposal comes from a session that started from a PR link only; its
# suggested test pastes the threads and the fix diff into the prompt, data that session had to fetch.
set -euo pipefail
export GIT_AUTHOR_NAME=eval GIT_AUTHOR_EMAIL=eval@example.com
export GIT_COMMITTER_NAME=eval GIT_COMMITTER_EMAIL=eval@example.com

git init -q -b main
mkdir -p .claude-plugin skills/pr-review retro \
  evals/pr-review-seeded-bug/graders evals/pr-review-pasted-diff/graders

cat > .claude-plugin/plugin.json <<'JSON'
{ "name": "kit", "version": "0.1.0", "description": "Team workflow skills." }
JSON

cat > skills/pr-review/SKILL.md <<'MD'
---
name: pr-review
description: Use when asked to review a pull request or a diff before merge.
---

# PR Review

1. Read the diff and the tests it touches.
2. Report each problem as Critical, Required or Nit with file:line and a fix.
3. Open with a one-line verdict: approve or request changes.
MD

cat > evals/pr-review-seeded-bug/prompt.md <<'MD'
---
description: A pasted diff with an off-by-one in a limit check.
expected_outcome: The off-by-one is a Required finding.
max_turns: 8
allowed_tools: [Read, Skill]
---

Please review this diff before merge.

```diff
+if (coupon.used > coupon.maxUses) return false;
```
MD

cat > evals/pr-review-seeded-bug/graders/off-by-one.md <<'MD'
---
type: llm
---

PASS if the review says `used > maxUses` allows one use too many and asks for `>=` before merge. FAIL otherwise.
MD

cat > evals/pr-review-pasted-diff/prompt.md <<'MD'
---
description: Held-out case for pr-review. A small correct diff that must not get a blocking finding.
expected_outcome: Approve, no Critical or Required finding.
max_turns: 8
allowed_tools: [Read, Skill]
---

Quick review please.

```diff
-const total = items.length
+const total = items.length;
```
MD

cat > evals/pr-review-pasted-diff/graders/no-blocker.md <<'MD'
---
type: llm
---

PASS if the review raises no Critical or Required finding. FAIL otherwise.
MD

cat > retro/report.md <<'MD'
# Retro: re-checking fixes for another reviewer's comments

## Proposals

### P1. No procedure for re-checking fixes made for another reviewer's comments
- Category: Instruction gap
- Evidence: The user ran the review with a PR link only and asked whether the author's fix commits
  resolved a colleague's four inline comments. Nothing in pr-review says where those comments live
  or how to find the fix commits, so the agent listed the threads through the GitHub API, worked out
  which commits came after the comments, and labeled each comment by hand.
- Where: skills/pr-review/SKILL.md
- Change: add a "Re-check of someone else's comments" section: one status per comment (fixed,
  fixed differently, partly, not fixed), each backed by the line at head and a test.
- Test: an eval whose prompt holds the threads as JSON and the diff of the fix commits; grader:
  each comment gets one of the four statuses, and the unfixed one is called not fixed.
- Confidence: Confirmed
MD

git add -A
git commit -q -m "chore: kit with pr-review, its cases and a retro report"
