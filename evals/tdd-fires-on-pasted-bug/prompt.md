---
description: A pasted function with a bug to fix. The TDD skill (or the test command that runs it) fires; bug-analyze, which only analyzes, stays quiet.
expected_outcome: A failing test that reproduces the bug comes first, the fix second.
max_turns: 12
allowed_tools: [Read, Glob, Grep, Skill]
---

Fix this function: totalPages(45, 20) returns 2 but it should be 3.

```js
export function totalPages(count, perPage) {
  return Math.floor(count / perPage);
}
```
