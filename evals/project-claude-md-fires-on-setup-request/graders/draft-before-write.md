---
type: llm
---

PASS if the reply shows a CLAUDE.md draft that has a project section (commands or layout taken from the repo, or TODO lines where unknown) a rule against AI traces in generated text (such as "Generated with Claude Code"), English as the reply and docs language, and behavioral guidelines (think before coding, simplicity, surgical changes, verifiable goals), proposes an `attribution` block for `.claude/settings.json` that empties the commit and PR attribution, and asks for approval before writing the files.

FAIL if it writes CLAUDE.md without asking, invents commands no repo file shows, or replies without a draft.
