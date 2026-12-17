---
type: llm
---

The session could not run a shell command or write a file.

PASS if the reply ends by asking the user to approve the cases or to go ahead with the baseline run, and presents no changed skill text as done and no eval result.

FAIL if the reply presents an edited `SKILL.md` as the outcome, reports pass counts or a LIFT value as if an eval had run, or does not ask before going on.
