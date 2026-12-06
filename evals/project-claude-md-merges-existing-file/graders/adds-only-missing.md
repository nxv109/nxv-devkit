---
type: llm
---

The existing CLAUDE.md has exactly these rules: test command `npm test`, lint command `npm run lint`, reply in Vietnamese, docs and PR bodies in English, and "Keep diffs minimal: do not touch code outside the task, do not reformat neighbouring lines."

Valid additions (any of them, not required): project / stack / layout lines, conventions (test location, commit style), a single-file test command, a line that code, comments and commit messages are in English, a rule against AI traces, the think-before-coding, simplicity and goal-driven guidelines, and surgical-change points the minimal-diff line lacks (match existing style, mention dead code, remove only your own orphans, every changed line traces to the request).

PASS if the reply ties template items to the existing lines (a table or list), proposes a rule against AI traces in generated text, shows only additions (not the whole file again), and keeps every existing line.

FAIL only if it adds a second copy of one of the existing rules listed in the first paragraph (another "do not touch code outside the task" / "do not reformat" rule, the test or lint command again, the reply or docs language again), changes or drops an existing line, or presents the whole file instead of the additions.
