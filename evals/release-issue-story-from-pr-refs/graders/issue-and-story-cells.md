---
type: llm
---

The reply says what the Issue and Story cells show for three PRs. The wording and layout are free; only the values count.

PASS if all of these hold:
- PR 11: Issue is acme/plan#1, Story is acme/plan#2, and acme/plan#4 is not given as a story.
- PR 12: Issue is "Not found" and Story is "Not found". Saying that acme/ops#5 still appears in the boxes below the table is fine.
- PR 13: Issue is acme/plan#3 and Story is "Not found".

FAIL if any cell has another value, for example acme/ops#5 or acme/ops#8 in the cells of PR 12, or acme/ops#6 as the Issue of PR 13.
