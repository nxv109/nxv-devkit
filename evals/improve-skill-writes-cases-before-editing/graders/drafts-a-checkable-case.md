---
type: llm
---

PASS if the reply drafts at least one new eval case for `meeting-notes` with a request a user could type (a transcript or notes to turn into minutes) and at least one grader stated as a fact checkable in the output, such as every action item naming an owner.

FAIL if the reply drafts no case, or its only graders judge the process ("the skill was followed", "the workflow ran") instead of the output.
